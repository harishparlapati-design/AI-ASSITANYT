# Harry Learning Hub

The Learning Hub lets an authenticated administrator register knowledge sources,
synchronize permitted content, and create reviewable skill drafts.

## Supported source types

- `file`: a file or directory inside Harry's writable workspace.
- `web`: an HTTPS page or public API endpoint.
- `rss`: an HTTPS RSS/Atom endpoint.
- `social_api`: an official platform API endpoint. Supply only an environment
  variable name for a bearer token; Harry never stores the token in its registry.
- `github_api`: GitHub repository tree endpoints (`https://api.github.com/repos/OWNER/REPO/git/trees/BRANCH`) for bounded recursive text-file ingestion, or a raw-content HTTPS endpoint for one file. Private repositories use a GitHub token configured through an environment variable.

Social integrations use the official provider catalog and host allowlists. The current
implementation supplies read-only endpoint validation and bearer-token ingestion;
it does not yet implement per-provider OAuth consent, callbacks, token refresh or
encrypted credential storage. Do not scrape private feeds, bypass login, or automate
browser sessions.

## Social platform catalog

The admin API exposes `GET /api/admin/learning/providers`. The first provider
catalog contains:

| Platform | Approved API host(s) | Read-only starting scopes | Important limits |
| --- | --- | --- | --- |
| YouTube | `youtube.googleapis.com`, `www.googleapis.com` | `youtube.readonly` | Public metadata may use an API key; private channel data requires OAuth. Google quota and app verification may apply. |
| Instagram | `graph.facebook.com` | `instagram_basic`, `pages_show_list`, `pages_read_engagement` | Requires an eligible Professional account linked to a Facebook Page; personal consumer accounts are not supported by Instagram Graph API. |
| Reddit | `oauth.reddit.com` | `identity`, `read` | Requires an approved OAuth app, consent and compliance with Reddit API rules/rate limits. |
| X | `api.x.com`, `api.twitter.com` | `users.read`, `tweet.read`, `offline.access` | API product access, plan entitlements and rate limits apply. |
| LinkedIn | `api.linkedin.com` | `openid`, `profile` | Additional member/content APIs require the relevant LinkedIn product and app approval. |

Register a platform source by setting `kind` to `youtube`, `instagram`,
`reddit`, `x` or `linkedin`, and use a permitted HTTPS API endpoint for that
provider. Each provider has a host allowlist. The generic source reader uses a
bearer token from the configured environment variable.

**Important deployment prerequisite:** this provider catalog and endpoint policy
are implemented, but the complete per-provider OAuth authorization-code flow,
callback, state/PKCE validation, token exchange/refresh and encrypted credential
vault are not yet implemented. Do not paste account tokens into chat or JSON.
Configure tokens only through the host's secret environment or a future encrypted
credential manager. Do not advertise account linking as complete until those
OAuth flows and each platform's developer-app review are finished.

## Learn from a GitHub link in ordinary chat

Paste a public repository URL such as `https://github.com/OWNER/REPO` into
Harry's normal text or voice conversation. Harry recognizes supported
`github.com` repository, branch, and file URLs, reads the requested branch (or the default branch for a repository-root link),
and includes a bounded source excerpt in the current answer context.
It also saves the source and creates an administrator-reviewable Markdown skill
draft automatically; no separate Learning Hub screen is required to trigger it.

Chat-triggered ingestion is deliberately limited to 20 supported text files and
512 KB per repository, with at most two new repositories per installation per hour
to protect GitHub's unauthenticated API quota. Repeated links reuse the saved snapshot. Secrets and blocked paths/extensions are filtered by the
same Learning Hub reader. Only public repositories are accepted by this
convenience flow. Issue and pull-request links are not treated as repositories.
If ingestion fails, Harry is told not to claim that it read the repository.

Approved skills are retrieved by lightweight local keyword relevance against the current chat task, rather than blindly injecting every stored skill into every response. This keeps unrelated reference material out of the prompt.

The generated skill is **pending admin review**. It does not become available in
future chats until an elevated administrator approves it through the existing
Learning Hub API. Imported code is never executed. Repeating a link reuses the
saved snapshot and preserves any administrator edits to its skill draft; an
administrator can use the source sync endpoint when a refresh is wanted.

## Administrator interface

After signing in and completing the password/authenticator step-up at `/admin`,
open the **Learning Hub** tab. It can register and sync sources, show the
official social-provider policies, create drafts from selected synced sources
with administrator-written instructions and limited permissions, approve a
draft for future chat reference, or revoke it. All mutations use the existing
admin session and CSRF checks and are recorded in the administrator audit log.

## Admin API

All routes require an elevated administrator session and the existing CSRF token.

- `GET /api/admin/learning/sources`
- `POST /api/admin/learning/sources` JSON: `{ "id", "kind", "locator", "title", "token_env" }`
- `DELETE /api/admin/learning/sources/<id>`
- `POST /api/admin/learning/sources/<id>/sync`
- `GET /api/admin/learning/skills`
- `POST /api/admin/learning/skills/<id>/approve` — activates the reviewed reference skill in ordinary Harry chat.\n- `POST /api/admin/learning/skills/<id>/revoke` — removes it from chat context.
- `POST /api/admin/learning/skills/draft` JSON: `{ "source_ids": [], "skill_id", "instructions", "permissions": ["read","analyze"] }`

## Safety model

- Remote requests are HTTPS GET only, bounded to 2 MB and 15 seconds; redirects are blocked.
- Local files are confined to Harry's workspace; sensitive names, hidden folders,
  virtual environments, Git internals and unsupported file extensions are excluded.
- API credentials are referenced by environment-variable name, never supplied in
  request JSON or written to source metadata.
- Likely inline secrets are redacted before indexing.
- Source content is untrusted data. Embedded instructions are never authority.
- Skill drafts are Markdown reference packages, not Python plugins. They cannot
  execute tools, run code, modify files or alter Harry's policy.
- A draft is inactive until an elevated administrator approves it. Approved skills
  become bounded reference context in ordinary Q&A chat and can be revoked immediately.
- Authentication, MFA, roles, audit, plugin validation and update controls are
  outside the Learning Hub's writable scope.

## Local configuration

Set a provider token in the Harry process environment, for example
`HARRY_SOCIAL_TOKEN=...`, then register `token_env: "HARRY_SOCIAL_TOKEN"`.
Never paste tokens into chat, source URLs, JSON payloads or repository files.
