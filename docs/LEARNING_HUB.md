# Harry Learning Hub

The Learning Hub lets an authenticated administrator register knowledge sources,
synchronize permitted content, and create reviewable skill drafts.

## Supported source types

- `file`: a file or directory inside Harry's writable workspace.
- `web`: an HTTPS page or public API endpoint.
- `rss`: an HTTPS RSS/Atom endpoint.
- `social_api`: an official platform API endpoint. Supply only an environment
  variable name for a bearer token; Harry never stores the token in its registry.
- `github_api`: GitHub API or raw-content HTTPS endpoints.

Social integrations must use official APIs and permissions granted by the account
owner. This initial adapter is deliberately generic: each provider's OAuth consent,
token refresh and rate-limit rules must be implemented for that provider before it
is advertised as a first-class connector. Do not scrape private feeds, bypass
login, or automate browser sessions.

## Admin API

All routes require an elevated administrator session and the existing CSRF token.

- `GET /api/admin/learning/sources`
- `POST /api/admin/learning/sources` JSON: `{ "id", "kind", "locator", "title", "token_env" }`
- `DELETE /api/admin/learning/sources/<id>`
- `POST /api/admin/learning/sources/<id>/sync`
- `GET /api/admin/learning/skills`
- `POST /api/admin/learning/skills/draft` JSON: `{ "source_ids": [], "skill_id", "instructions", "permissions": ["read","analyze"] }`

## Safety model

- Remote requests are HTTPS GET only, bounded to 2 MB, 15 seconds and same-host redirects.
- Local files are confined to Harry's workspace; sensitive names, hidden folders,
  virtual environments, Git internals and unsupported file extensions are excluded.
- API credentials are referenced by environment-variable name, never supplied in
  request JSON or written to source metadata.
- Likely inline secrets are redacted before indexing.
- Source content is untrusted data. Embedded instructions are never authority.
- Skill drafts are Markdown reference packages, not Python plugins. They cannot
  execute tools, run code, modify files or alter Harry's policy.
- A draft is not installed or active. Admin review and a separate approval process
  are required before any future skill activation.
- Authentication, MFA, roles, audit, plugin validation and update controls are
  outside the Learning Hub's writable scope.

## Local configuration

Set a provider token in the Harry process environment, for example
`HARRY_SOCIAL_TOKEN=...`, then register `token_env: "HARRY_SOCIAL_TOKEN"`.
Never paste tokens into chat, source URLs, JSON payloads or repository files.
