# HARRY CONNECT — ChatGPT ↔ Freebuff Bidirectional Bridge

Status: architecture and implementation specification; not yet deployed or connected to a live Freebuff runtime.

## 1. Goal and operating model

Provide a secure, auditable bridge so a task started in a ChatGPT conversation can be handed to the HARRY/Freebuff agent, and Freebuff can return acknowledgements, progress, test results, artifacts and failures into the same task record. ChatGPT remains the conversational interface; Freebuff/Codex/Antigravity remain execution environments. GitHub remains the source of truth for code. Supabase stores task state and bridge events.

This is not a mechanism to stream every private ChatGPT message automatically. Only the instruction and context explicitly selected for a task are transmitted. A tool call from ChatGPT creates or checks a task; it does not grant Freebuff blanket access to the conversation or account.

## 2. Topology

```text
User
  |
  v
ChatGPT conversation (text or voice)
  |  explicit tool call with scoped task payload
  v
Private HARRY CONNECT MCP plugin (ChatGPT)
  |  HTTPS + authenticated request
  v
HARRY Bridge API / Supabase Edge Functions
  |                 |
  |                 +--> Postgres task/event ledger + RLS
  |                 +--> Realtime notifications (optional)
  |
  v
Outbound authenticated agent channel (poll / SSE / WebSocket)
  |
  v
Freebuff desktop agent
  |-- policy gate + task runner
  |-- Codex / Antigravity / approved model providers
  |-- bounded local MCP capabilities
  |
  +--> GitHub branches / PRs / CI
  +--> progress, logs (redacted), artifacts, results
       back through Bridge API to ChatGPT task tools
```

The desktop agent initiates outbound HTTPS connections. Do not expose a desktop machine with a raw public port. If persistent push is needed, use an authenticated outbound WebSocket or SSE channel; otherwise use short polling with leases and backoff.

## 3. ChatGPT plugin tool contract

Expose narrow, typed operations only:

- `submit_harry_task`: instruction, acceptance criteria, priority, risk class, selected context references, requested capability scopes, idempotency key. Returns task ID and accepted/rejected state.
- `get_harry_task_status`: task ID; returns state, current phase, agent heartbeat and latest event timestamp.
- `get_harry_task_result`: task ID; returns concise outcome, verification evidence, artifact/PR references and redacted error summary.
- `list_harry_tasks`: filters by state/time; returns only tasks owned by the authenticated user.
- `cancel_harry_task`: task ID and reason; cancellation is cooperative and recorded.
- `request_harry_approval` / `resolve_harry_approval`: optional approval workflow; approval must be tied to an exact action, parameters, expiry and task.

Do not expose arbitrary SQL, arbitrary filesystem paths, arbitrary shell, credential retrieval, or a generic unrestricted proxy through the plugin.

## 4. Bridge API

Version all endpoints under `/v1`. Suggested operations:

- `POST /v1/tasks` — create task (ChatGPT identity).
- `GET /v1/tasks/{id}` — read task status.
- `GET /v1/tasks/{id}/events?after={cursor}` — ordered event stream/history.
- `POST /v1/agent/claim` — agent claims eligible task with lease.
- `POST /v1/agent/tasks/{id}/heartbeat` — renew lease and report phase.
- `POST /v1/agent/tasks/{id}/events` — append progress/log/result event.
- `POST /v1/agent/tasks/{id}/complete` — submit final result and verification evidence.
- `POST /v1/tasks/{id}/cancel` — request cancellation.
- `POST /v1/approvals/{id}/decision` — record exact approval/denial.

Every request validates identity, owner, task state, capability scope, payload size, schema and rate limits. Use idempotency keys for task creation and event submission. The agent can claim only tasks assigned to its registered installation.

## 5. Task lifecycle

Allowed states:
`queued → claimed → running → awaiting_approval → running → verifying → succeeded`.
Terminal alternatives: `failed`, `cancelled`, `expired`, `rejected`.

Enforce transitions server-side. Use leases with expiry, heartbeat timestamps, bounded retries with exponential backoff, deduplication, event sequence numbers and a dead-letter state. A disconnected agent must not leave a task falsely marked running forever. Cancellation is a request; report whether it was acknowledged and whether work had already completed.

## 6. Persistent data model (Supabase)

Create via reviewed migrations, not ad-hoc client writes:

- `bridge_agents`: id, owner_id, installation_id, display_name, status, capabilities, last_seen_at, created_at, revoked_at.
- `bridge_tasks`: id, owner_id, created_by, assigned_agent_id, title, instruction, context_refs, acceptance_criteria, risk_class, requested_scopes, state, idempotency_key, lease_expires_at, created_at, updated_at, completed_at.
- `bridge_events`: id, task_id, owner_id, sequence, actor_type, actor_id, event_type, phase, message, payload_redacted, created_at.
- `bridge_approvals`: id, task_id, owner_id, action_digest, action_summary, parameters_redacted, requested_scopes, status, expires_at, decided_at, decided_by.
- `bridge_credentials`: avoid storing raw agent secrets; if unavoidable store only server-side hashes/metadata and rotate/revoke. Prefer platform secret storage for signing keys.

Use UUID primary keys, foreign keys, indexes on owner/state/created_at and task/sequence, uniqueness for (owner_id, idempotency_key) and (task_id, sequence). Keep sensitive payloads out of event logs. Define retention and deletion policy.

### RLS and privilege boundaries

Enable RLS on every exposed table. Authenticated owner can read only rows where owner_id matches their verified identity. Clients cannot directly insert state transitions, assign agents, alter approvals, or write privileged events. Only Edge Functions using server-side service credentials perform validated mutations. Never ship service-role keys to ChatGPT, browser clients, or desktop config. The agent receives a separate revocable credential limited to its installation and assigned tasks.

## 7. Identity, authentication and cryptography

- ChatGPT plugin authenticates to Bridge API with an OAuth/OIDC flow or short-lived scoped token supported by the plugin hosting model.
- Freebuff agent registers as a distinct installation and uses a revocable, rotated device credential. Prefer asymmetric device identity and signed requests; never reuse a user's Supabase key.
- TLS for all network traffic; sign task envelopes and validate timestamps/nonces to prevent replay.
- Store secrets in OS credential storage on desktop and platform secret storage on server. Never commit credentials.
- MFA/step-up authentication for enrollment, credential rotation, destructive or privileged actions.
- Bind every task and approval to the authenticated owner; model text is never proof of identity or permission.
- Redact secrets, personal data and large raw logs before persistence or return to ChatGPT.

## 8. Execution policy and approvals

Classify tasks:
- Read-only analysis and repository inspection: may run automatically within granted scopes.
- Changes on isolated feature branches, tests and draft PRs: may run within an explicitly enabled development scope.
- Merge, production deployment, database schema changes, account/social posting, external messaging, purchases, deletion, security-policy changes, secret access or broad filesystem access: require explicit, exact, time-limited approval.

Approval must display the concrete target, diff/action, parameters and expected impact. An approval for one action does not authorize later actions. Never bypass MFA or the owner's admin authority. Keep the current bounded local MCP allowlist; do not expand it into arbitrary shell execution.

## 9. Live synchronization and ChatGPT limitations

The task ledger is the shared source of truth. Freebuff writes events; ChatGPT reads them through status/event tools when the conversation invokes those tools. The plugin can return the latest progress in the current conversation. A backend cannot assume it can inject unsolicited text into an already-open ChatGPT conversation or guarantee continuous live streaming in every ChatGPT surface. For near-live updates, use bounded polling or an MCP app view backed by Realtime; show last-updated time and stale/offline status. Do not claim a live connection until agent heartbeat and round-trip tests pass.

Voice conversations use a separate voice runtime. Voice content is shared with Freebuff only when the host invokes the bridge tool with the selected transcript/context; do not assume automatic full transcript access.

## 10. Reliability, observability and privacy

Use structured event types, correlation IDs, bounded payload sizes, pagination, cursor-based reads, retry/backoff, timeouts, rate limits and health checks. Record audit events for enrollment, task creation, claims, approvals, cancellation, completion, credential changes and revocation. Do not store full conversation transcripts by default. Provide user-visible agent online/offline, permission scopes, task history, revoke control and emergency stop. Keep logs redacted and apply retention limits.

## 11. Implementation sequence

1. Inspect the existing HARRY repository, current PR #13 local MCP contract, Supabase project schema, Edge Functions, auth model and deployment setup. Preserve existing work; do not overwrite unrelated code.
2. Confirm the HARRY Supabase project and use a development branch or migration review before changing schema. If database connectivity is unavailable, stop and report; do not guess project state.
3. Implement migration + RLS + indexes + state-transition functions.
4. Implement Bridge Edge Functions with schema validation, owner/agent auth, idempotency, leases, event ordering, redaction and approval enforcement.
5. Implement the Freebuff outbound agent adapter; connect only through the documented HTTPS API. Keep local MCP tools bounded.
6. Implement the private ChatGPT MCP plugin against the deployed Bridge API, with only the typed tools above. Do not publish publicly.
7. Add tests: unauthorized owner access, cross-agent task access, replay, duplicate submission, expired lease, invalid state transition, approval mismatch/expiry, cancellation, secret redaction, payload limits, disconnect/reconnect and end-to-end round trip.
8. Deploy to staging, enroll one agent, run a harmless diagnostics task, verify ChatGPT→Freebuff→ChatGPT round trip and CI, then request approval before production rollout.

## 12. Acceptance criteria

The bridge is complete only when:
- A task submitted from ChatGPT is durably accepted and visible to the registered Freebuff agent.
- The agent claims it with a valid lease and reports heartbeat/progress.
- The result and verification evidence are retrievable in the same ChatGPT conversation through the plugin.
- Unauthorized users/agents cannot read or mutate another owner's tasks.
- High-risk actions cannot execute without a matching valid approval.
- Duplicate/replayed requests do not duplicate work.
- Disconnect/reconnect, cancellation, expiry and retries behave predictably.
- Secrets and unselected conversation content are not exposed.
- CI, security checks and an end-to-end staging test pass.

## 13. Current integration facts and blockers

At the time this specification was written:
- GitHub repository access is available to the ChatGPT session.
- A Supabase project named `harishparlapati-design's Project` exists and reports healthy, but database inspection timed out in this session; its schema and deployed functions have not yet been verified.
- Freebuff desktop/runtime is not directly callable from this ChatGPT session. A reported local MCP connection is not proof that ChatGPT can reach Freebuff.
- No public HTTPS Bridge API or ChatGPT bridge plugin has been verified as deployed.
- The existing local MCP server is not, by itself, the reverse ChatGPT-to-Freebuff bridge.
Therefore this document is architecture/specification, not a claim that live synchronization is already working.

## 14. Required final status report

For each implementation pass, report: files changed and commit/PR, migrations applied (or not), deployed endpoints, plugin installation/tool availability, agent enrollment/heartbeat, tests run with exact results, security checks, remaining blockers and any user-side action that is genuinely unavoidable. Separate verified facts from assumptions. Never report "connected", "live", "complete" or "deployed" without evidence.
