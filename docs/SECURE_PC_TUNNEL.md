# HARRY on your PC with secure remote access

This is the **PC-hosted + Cloudflare Tunnel** option. Harry runs on the Windows PC; Cloudflare Tunnel provides an outbound-only connection so you do not open router ports or expose Ollama. This is not cloud hosting: if the PC is off, asleep, disconnected, or Windows has not logged in after a reboot, Harry is unavailable.

## Security model (required)

- Harry's Flask UI must stay bound to 127.0.0.1 (the default). Do not set ui.host to 0.0.0.0.
- Publish only http://127.0.0.1:8765 through Cloudflare Tunnel.
- Before creating a public hostname route, create a Cloudflare Access self-hosted application for that exact hostname. Add an Allow policy limited to your own verified email address and enable a one-time PIN or your organisation's identity provider. Test from a private/incognito browser before using it.
- Cloudflare Access is the external authentication gate. Do not assume Harry's local loopback-only remote-token guard protects requests arriving through a local tunnel proxy.
- Never expose port 11434 (Ollama), Windows remote desktop, or any other local service.
- Keep the tunnel token private. Do not commit it, paste it into chat, or put it in command history. The runner uses Cloudflared's token-file option and the installer applies a restrictive Windows ACL to the token directory.
- Use a strong unique Harry account password and enroll MFA where the account flow supports it. Cloudflare Access and Harry account security are separate layers.

## One-time Cloudflare setup

1. Install the official cloudflared Windows client and make sure cloudflared.exe is on PATH.
2. In the Cloudflare Zero Trust dashboard, create a remotely-managed tunnel named harry-pc.
3. Configure its published application route:
   - Hostname: a hostname on a domain in your Cloudflare account, for example harry.yourdomain.com.
   - Service type: HTTP.
   - Origin URL: http://127.0.0.1:8765.
4. Create the Cloudflare Access self-hosted application and the email-restricted Allow policy for that hostname before sharing or using the hostname. Deny everyone else. Do not create a public bypass policy.
5. Copy the tunnel token from the tunnel's connector setup page. On your PC, create:
   %LOCALAPPDATA%\Harry\secrets\cloudflared-token
   Paste only the token into that file and save it. Keep the file private; the installer below applies a restrictive Windows ACL.
6. In PowerShell, from this repository, run:
   Set-ExecutionPolicy -Scope Process Bypass
   .\scripts\install_harry_secure_tunnel.ps1
7. Sign in to Windows. The scheduled task starts Harry and the tunnel at user logon and restarts either process if it exits.
8. From a phone on mobile data, open the hostname. Confirm Cloudflare Access asks for your approved identity and only then displays Harry. Test an unauthorised email and confirm it is denied.

Official setup references:
- https://developers.cloudflare.com/tunnel/get-started/
- https://developers.cloudflare.com/tunnel/reference/run-parameters/

## Local checks and operations

- Local dashboard: http://127.0.0.1:8765.
- Logs: %LOCALAPPDATA%\Harry\logs\tunnel-harry.out.log, tunnel-harry.err.log, cloudflared.out.log, and cloudflared.err.log.
- Task status: Get-ScheduledTask -TaskName 'HarryAI-SecureTunnel'.
- Stop: Stop-ScheduledTask -TaskName 'HarryAI-SecureTunnel'.
- Remove auto-start: Unregister-ScheduledTask -TaskName 'HarryAI-SecureTunnel' -Confirm:$false.
- Revoke/rotate: rotate the tunnel token in Cloudflare, replace the local token file, then restart the task.
- For a PC reboot, sign in to the Windows account to trigger the interactive scheduled task. Keep the PC awake and connected to power/network.

## Limits and honest status

- This option cannot run while the PC is powered off or asleep. For PC-off availability, move the backend and a self-hosted model to a cloud VM; that is a separate deployment and requires a suitable machine and persistent storage.
- The tunnel does not install Python dependencies, create a Cloudflare account/domain, or provision a tunnel token.
- The scripts have been added to source control but must be run and tested on the target Windows PC. Do not describe HARRY as live until the phone test above succeeds.
- Do not use a temporary Quick Tunnel for a permanent personal assistant endpoint.
