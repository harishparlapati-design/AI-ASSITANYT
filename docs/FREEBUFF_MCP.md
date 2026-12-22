# Freebuff local MCP connection

HARRY exposes a deliberately read-only MCP server for local project inspection. It does not expose terminal execution, arbitrary file writes, secrets, runtime databases, logs, or personal data.

## Install on Windows

1. Clone the `harry/custom-mcp-server` branch of this repository.
2. Open PowerShell in the repository root.
3. Create/activate your existing Python environment, then run:

   `python -m pip install -r requirements-mcp.txt`

4. In Freebuff → Integrations → Custom MCP → This computer, set Name to `HARRY` and command to `python`, with arguments `-m harry_core.mcp_server` and working directory set to the repository root (if the UI offers that field).
5. If Freebuff only accepts a single npx command, do not substitute a generic filesystem server. Use the local Python command through its supported command/args fields, or wait for an npm wrapper release.

The server uses stdio and only runs while Freebuff is open. It resolves the repository root from the installed module; `HARRY_ROOT` can override it. The three tools are `harry_project_info`, `list_harry_files`, and `read_harry_file`.

This initial bridge is read-only. Code changes, shell commands, deployments, credentials, and account actions are intentionally not exposed until HARRY's admin-session authorization is wired into each tool and tested.
