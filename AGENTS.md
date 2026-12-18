# AGENTS.md

Read `skills/ask-questions-if-underspecified.md`. Follow `skills/screenshot.md` when doing visual verification.

## Agent-specific notes

- Muse in Michael's assistant environment: see [`agents/muse.md`](agents/muse.md) for machine-specific SSH, deploy, screenshot, and Starbucks-refresh notes that do not apply to other agents.

## Cursor Cloud specific instructions

This repository is the source for the static personal website **michael-chang.ca**, built with [Zola](https://www.getzola.org/) (a Rust static site generator). There is no backend, database, or package manager — the only dependency is the `zola` binary, and the build output is static HTML/CSS/JS.

### Services

| Service | Required | Command | URL |
|---|---|---|---|
| Zola dev server | Yes (for local preview) | `zola serve` | http://127.0.0.1:1111/ (live reload on :1112) |

To expose the dev server on all interfaces (useful in the cloud VM): `zola serve --interface 0.0.0.0 --port 1111`.

### Build / check / run

- Build: `zola build` → outputs to `public/` (gitignored).
- "Lint"/validation: `zola check` validates internal links and the site structure (closest thing to a lint/test step; there is no separate test suite).
- Starbucks history tests: `python3 -m unittest discover -s tests -p 'test_*.py'` (run when touching `scripts/starbucks_history.py`, Starbucks import logic, or related Starbucks data generation).
- Serve (dev): `zola serve` (see table above). See `README.md` for the documented workflow.

### Non-obvious notes

- The config file is named `zola.toml`, not the Zola default `config.toml`. **Zola >= 0.22 reads `zola.toml` natively**, so plain `zola serve` / `zola build` / `zola check` work. On older Zola versions you would need to pass `--config zola.toml`.
- For production deployments, tell the human to run `./deploy.sh` rather than attempting deployment directly. The script runs `zola build` and then `rsync`s `public/` to NearlyFreeSpeech over SSH (`ssh.nyc1.nearlyfreespeech.net`), which authenticates with an SSH key authorized on NearlyFreeSpeech when the machine has one set up, and otherwise falls back to an interactive password prompt. The host key must also be accepted once interactively. Not every machine working in this repo has a key, so expect the password prompt. Do not run it for local testing.
- `themes/` is intentionally empty (no external theme dependency).
- Playwright is not a project dependency (there is no `package.json`); `npx playwright` fetches the latest release on demand. Each release needs its matching browser build, so on a fresh machine, or after `npx` picks up a new Playwright version, run `npx playwright install chromium` once (about 100 MB, cached outside the repo, e.g. `~/Library/Caches/ms-playwright` on macOS). Without it, `npx playwright screenshot` prints only a banner and writes no image.
- `screenshots/` is gitignored; screenshots are local artifacts and are not committed.

### Styling

- Provide matching light- and dark-mode CSS styles for site UI and visual assets, including styles embedded inside standalone SVGs.

## Completion workflow

When finishing any work in the repository, including work that is not being committed or submitted as a PR:

1. Run `zola check`.
2. Inspect the diff against `main` and determine which site pages are visually affected. Explore `content/`, `templates/`, and related paths as needed — do not assume a fixed page list.
3. Follow [`skills/screenshot.md`](skills/screenshot.md) to run the site and capture full-page screenshots for affected pages. Keep screenshot artifacts local; `.gitignore` excludes their contents while retaining `screenshots/.gitkeep`.
4. If opening or updating a PR, include screenshots in the PR description:
   - **Cursor Cloud agents:** save under `/opt/cursor/artifacts/screenshots/` and embed using absolute artifact paths (e.g. `<img alt="..." src="/opt/cursor/artifacts/screenshots/...">`); they are uploaded automatically.
   - **Other agents:** upload each screenshot via whatever your environment provides (GitHub web UI, `gh`, API, etc.) and embed with standard markdown (`![description](url)`) or HTML `<img>` tags pointing at the hosted image URLs.

If nothing renderable changed, screenshot the home page (`/`) as a fallback so the work still includes a visual check, following `skills/screenshot.md`.

## Commits

When committing, follow all of these:

- [`skills/commit-work.md`](skills/commit-work.md): staging, splitting, and Conventional Commits format.
- [`skills/cl-descriptions.md`](skills/cl-descriptions.md): write the first line as a short imperative summary and use the body for what and why.
- [`skills/small-cls.md`](skills/small-cls.md): keep each commit one self-contained change, and put refactors in separate commits from fixes or features.
