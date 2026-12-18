# Harry website and hosted launch

## Stage 1 — public information site

The static site lives in `site/` and is deployed by
`.github/workflows/pages.yml`. It contains no assistant runtime, account
registration, chat endpoint, analytics script or external font dependency.

Expected GitHub Pages address:

`https://harishparlapati-design.github.io/AI-ASSITANYT/`

Before the first deployment, a repository administrator must open
**Settings → Pages → Build and deployment → Source** and select **GitHub Actions**.
After this PR is merged into `dev`, the Pages workflow runs on changes to
`site/` and publishes only that directory. The repository's default branch is
currently `main`; the deployment workflow intentionally listens to `dev` so
the protected/default branch is not changed.

## Mandatory public-repository security gate

The repository is currently public. A scan of its current `main` tree found
personal files that must not be in a public source repository:

- `hareesh_voice_profile.pkl` (voice profile)
- `voice_samples/sample1.wav` through `sample10.wav` (recorded voice samples)
- `venv/` (a committed Python virtual environment)

The current `dev` tree does not contain those paths, but deleting them in a new
commit is not sufficient: the blobs remain available through Git history.
Before announcing the public website, make the repository private temporarily,
remove these files from all Git history with a reviewed history-rewrite, and
re-check the rewritten repository for secrets and personal data. Re-enrol the
voice profile locally if it was exposed and treat the voice recordings as
disclosed. Do not upload these files to Pages.

## Stage 2 — live Harry application

The hosted application is separate from GitHub Pages. Existing deployment
assets are in `deploy/`:

- Docker image: `deploy/Dockerfile`
- Fly.io configuration: `deploy/fly.toml` (Mumbai region)
- HTTPS reverse proxy example: `deploy/Caddyfile`
- Persistent storage and account database are expected under `/data`

A live deployment needs an owner-controlled hosting account, a persistent
volume, a unique app name, a generated `HARRY_SESSION_SECRET`, and the chosen
inference provider's API key stored only as a hosting secret. The hosted
application deliberately has no public sign-up; create the owner account
through the documented server command after deployment.

The repository's deployment notes estimate a small always-on Fly.io setup at
about US$7.15/month for compute and disk, before inference usage. This is an
estimate, not a live quote. No hosting resource has been created and no paid
service has been activated.

Do not configure automatic production deployment until the owner has approved
the hosting provider and any recurring charges. Verify HTTPS, login, CSRF,
streaming chat, document persistence, tenant isolation and restart recovery
against the actual public URL before calling the service live.
