"""Bounded local MCP bridge for Freebuff to inspect and diagnose a HARRY checkout.

Run from the repository root with: python -m harry_core.mcp_server
Exposes bounded source inspection and a fixed allowlist of diagnostic commands.
It never exposes arbitrary shell execution, arbitrary file writes, or secrets.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from mcp.server.fastmcp import FastMCP

ROOT = Path(os.environ.get("HARRY_ROOT", Path(__file__).resolve().parents[1])).resolve()
MAX_FILE_BYTES = 200_000
MAX_CHECK_TIMEOUT = 300
MAX_CHECK_OUTPUT = 20_000
SAFE_CHECKS = {
    "compile": [sys.executable, "-m", "compileall", "-q", "harry_core", "main.py", "tests", "tools"],
    "imports": [sys.executable, "tests/import_check.py"],
    "mcp-security": [sys.executable, "tests/mcp_server_test.py"],
    "coder-safety": [sys.executable, "tests/autonomous_coder_test.py"],
    "dashboard": [sys.executable, "tests/dashboard_test.py"],
    "diagnostics": [sys.executable, "main.py", "--check"],
}
ALLOWED_SUFFIXES = {".py", ".md", ".toml", ".ini", ".cfg", ".json", ".yaml", ".yml", ".txt", ".ps1", ".bat", ".js", ".ts", ".html", ".css"}
DENIED_PARTS = {".git", ".venv", "venv", "__pycache__", "node_modules", "data", "logs", "secrets", ".env"}

mcp = FastMCP("HARRY")

def _safe_path(relative_path: str) -> Path:
    candidate = (ROOT / relative_path).resolve()
    if candidate != ROOT and ROOT not in candidate.parents:
        raise ValueError("Path is outside the HARRY repository")
    parts = candidate.relative_to(ROOT).parts
    if any(part.lower() in DENIED_PARTS or part.lower().startswith(".env.")
           for part in parts):
        raise ValueError("This path is excluded from MCP access")
    return candidate

@mcp.tool()
def harry_project_info() -> dict:
    """Return the configured HARRY repository root and read-only access policy."""
    return {"project": "HARRY", "root": str(ROOT), "mode": "read-only", "max_file_bytes": MAX_FILE_BYTES}

@mcp.tool()
def list_harry_files(directory: str = ".", limit: int = 200) -> list[str]:
    """List source/document files in a repository directory (maximum 200)."""
    folder = _safe_path(directory)
    if not folder.is_dir():
        raise ValueError("Directory does not exist")
    limit = max(1, min(int(limit), 200))
    results = []
    for path in sorted(folder.rglob("*")):
        parts = path.relative_to(ROOT).parts
        if any(part.lower() in DENIED_PARTS or part.lower().startswith(".env.")
               for part in parts):
            continue
        # Never follow a symlink that resolves outside the project.
        try:
            resolved = path.resolve()
            if resolved != ROOT and ROOT not in resolved.parents:
                continue
        except OSError:
            continue
        if path.is_file() and path.suffix.lower() in ALLOWED_SUFFIXES:
            results.append(path.relative_to(ROOT).as_posix())
            if len(results) >= limit:
                break
    return results

@mcp.tool()
def run_harry_check(check: str, timeout_seconds: int = 120) -> dict:
    """Run one named, fixed HARRY diagnostic/test command; arbitrary commands are never accepted."""
    name = str(check or "").strip().lower()
    if name not in SAFE_CHECKS:
        raise ValueError("Unknown check. Allowed checks: " + ", ".join(sorted(SAFE_CHECKS)))
    try:
        timeout = max(1, min(int(timeout_seconds), MAX_CHECK_TIMEOUT))
    except (TypeError, ValueError):
        raise ValueError("timeout_seconds must be an integer")
    try:
        completed = subprocess.run(list(SAFE_CHECKS[name]), cwd=str(ROOT),
                                   capture_output=True, text=True, encoding="utf-8",
                                   errors="replace", timeout=timeout, shell=False)
        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        return {"check": name, "ok": completed.returncode == 0,
                "exit_code": completed.returncode, "timed_out": False,
                "stdout": stdout[-MAX_CHECK_OUTPUT:],
                "stderr": stderr[-MAX_CHECK_OUTPUT:],
                "output_truncated": len(stdout) > MAX_CHECK_OUTPUT or len(stderr) > MAX_CHECK_OUTPUT}
    except subprocess.TimeoutExpired as exc:
        return {"check": name, "ok": False, "exit_code": None, "timed_out": True,
                "stdout": str(exc.stdout or "")[-MAX_CHECK_OUTPUT:],
                "stderr": str(exc.stderr or "")[-MAX_CHECK_OUTPUT:],
                "output_truncated": False}


@mcp.tool()
def read_harry_file(path: str) -> str:
    """Read one permitted text/source file. Secrets, runtime data and binaries are blocked."""
    target = _safe_path(path)
    if not target.is_file():
        raise ValueError("File does not exist")
    if target.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError("File type is not permitted")
    if target.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("File exceeds the 200 KB read limit")
    return target.read_text(encoding="utf-8", errors="replace")

if __name__ == "__main__":
    mcp.run(transport="stdio")
