# HARRY browser preview — GitHub Codespaces

This is an additive browser interface in `web/`. It does not replace or delete the existing desktop assistant, voice samples, or Mana Telugu Voice Studio.

## Run in Codespaces

1. Open this repository and select **Code → Codespaces → Create codespace** on branch `safe/harry-browser-interface`.
2. In the Codespaces terminal run:

   ```bash
   python -m uvicorn server:app --app-dir web --host 0.0.0.0 --port 8000
   ```

3. Open forwarded port **8000**.

## Connect the model

The browser server calls Ollama's HTTP API. Ollama must be reachable from the Codespace. Set:

- `OLLAMA_BASE_URL`: reachable Ollama API base URL (default `http://127.0.0.1:11434`)
- `OLLAMA_MODEL`: model name (default `llama3.1`)

A Codespace cannot automatically reach Ollama running on your personal Windows laptop at `127.0.0.1`. The Codespace's localhost is the cloud container. If you run Ollama only on your laptop, the browser preview will show the connection as unavailable until a secure, reachable model endpoint is configured. Do not expose Ollama publicly without authentication and network restrictions.

## Current scope and limits

- Working browser chat API bridge to a reachable Ollama server.
- Telugu/English/Hindi text support follows the model's capabilities.
- Browser speech playback and optional browser speech recognition, subject to browser voice/language support.
- Existing Android Voice Studio remains in its original folder.
- CAD/3D, camera vision, native wake-word listening, desktop control, persistent user memory, and approved skill execution are not connected in this first browser preview.
- No shell/tool execution is exposed through the browser API.

## Safety

The browser bridge is intentionally chat-only. Do not expose the legacy desktop action loop or generated Python tool loader directly to the internet. Before enabling skills, add authentication, per-action approvals, sandboxing, audit logs, and rollback.
