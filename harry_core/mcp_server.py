"""Read-only MCP bridge for Freebuff to inspect a local HARRY checkout.

Run from the repository root with: python -m harry_core.mcp_server
Only exposes bounded project inspection; it does not execute commands or edit files.
"""
from __future__ import annotations

import os
from pathlib import Path
from mcp.server.fastmcp import FastMCP

ROOT = Path(os.environ.get("HARRY_ROOT", Path(__file__).resolve().parents[1])).resolve()
MAX_FILE_BYTES = 200_000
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
