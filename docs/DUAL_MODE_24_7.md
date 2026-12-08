# Harry dual-mode 24/7: safe preparation (free-first)

This is preparation only. Nothing is deployed, published, or purchased.

## Current architecture constraint

The current hosted Docker image excludes Ollama/local models. Its hosted documentation uses hosted provider adapters for inference. That conflicts with the requirement to avoid ChatGPT, Freebuff, Claude, and all external AI APIs at runtime. Do not deploy the current hosted configuration as the final cloud assistant and do not add provider API keys.

To work with the Windows PC off, the cloud node must run Harry plus a self-hosted local inference runtime and a model that fits the actual VM RAM/CPU/GPU. The Windows companion separately runs local Ollama and provides microphone, speaker, screen and desktop access.

## Target topology

- Windows companion: Harry desktop runtime + local Ollama + user-approved microphone/screen/desktop access.
- Cloud node: Harry web/API + durable storage + self-hosted inference only.
- Android/browser: HTTPS PWA to cloud.
- Companion connection: outbound-initiated encrypted channel, device pairing, rotating credentials, revocation and audit. Never expose Ollama or the Windows dashboard directly to the public internet.

The cloud node must remain useful with Windows off. Windows microphone and desktop actions are unavailable while that companion is offline. Free VM availability and 24/7 guarantees are not assured.

## Windows auto-start

From PowerShell in the Harry checkout, run:

    Set-ExecutionPolicy -Scope Process Bypass
    .\scripts\install_harry_startup.ps1

To enable microphone voice mode after sign-in (only on a private device):

    .\scripts\install_harry_startup.ps1 -Voice

The task starts at interactive user logon, runs the UI and restarts Harry after process exit. Logs are under %LOCALAPPDATA%\Harry\logs. Windows must remain powered on and awake. This is not a pre-login Windows service. The script does not open firewall ports.

Remove the task with:

    Unregister-ScheduledTask -TaskName 'HarryAI-24x7' -Confirm:$false

## Cloud work still required

1. Add a self-hosted inference runtime and verify the selected free VM can run the chosen model within RAM/CPU limits.
2. Ensure cloud chat calls only the self-hosted model; fail closed if unavailable, never fall back to external AI APIs.
3. Implement authenticated companion pairing, TLS, rotating device tokens, replay protection, revocation and audit.
4. Persist accounts, memory, documents and tasks on durable storage; encrypt backups and test restore.
5. Test authorization, CSRF, tenant isolation, rate limits, prompt-injection boundaries, device revocation and reconnect behavior.
6. Check the provider's current free quotas, VM capacity, storage, egress, card verification and suspension rules.
7. Obtain explicit approval for provider/account, domain, public exposure and any potentially billable terms. No deployment before approval.

## Acceptance criteria

- Windows task starts at logon and recovers after Harry exits.
- Cloud PWA is HTTPS and works while Windows is off.
- Cloud inference works with outbound AI API access blocked.
- Companion pairing, token rotation and revocation pass tests.
- Data survives reboot and restore tests.
- Owner can inspect health, logs, resource use and backup status.

## Free 24/7 reality

Free-first is a target, not an uptime guarantee. Free VM capacity may be unavailable or reclaimed, and inference may exceed resource limits. If no suitable free machine exists, leave cloud deployment paused rather than switching to paid compute or external AI inference.
