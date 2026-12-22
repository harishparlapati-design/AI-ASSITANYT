# Freebuff local MCP connection

HARRY exposes a bounded local MCP server for project inspection and predefined diagnostics. It does not expose arbitrary terminal execution, arbitrary file writes, secrets, runtime databases, logs, or personal data.

## Install on Windows

1. Clone the `harry/custom-mcp-server` branch of this repository.
2. Open PowerShell in the repository root.
3. Create/activate your existing Python environment, then run:

   `python -m pip install -r requirements-mcp.txt`

4. In Freebuff → Integrations → Custom MCP → This computer, set Name to `HARRY` and command to `python`, with arguments `-m harry_core.mcp_server` and working directory set to the repository root (if the UI offers that field).
5. If Freebuff only accepts a single npx command, do not substitute a generic filesystem server. Use the local Python command through its supported command/args fields, or wait for an npm wrapper release.

The server uses stdio and only runs while Freebuff is open. It resolves the repository root from the installed module; `HARRY_ROOT` can override it. The read-only tools are `harry_project_info`, `list_harry_files`, and `read_harry_file`. The `run_harry_check` tool can also run a fixed allowlist of local checks: `compile`, `imports`, `mcp-security`, `coder-safety`, `dashboard`, and `diagnostics`.

The bridge does not expose arbitrary shell commands, arbitrary file writes, deployments, credentials, or account actions. Diagnostic execution is restricted to fixed Python commands, bounded to five minutes, and returns bounded output. Code changes remain Freebuff's separate development workflow; review every diff and preserve HARRY's admin/MFA controls.
