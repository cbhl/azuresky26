# Muse notes — Michael's assistant environment

This file is for Muse working in Michael's personal assistant environment
(the Linux VM where this repo is cloned at `~/workspace/azuresky26`). It
records facts about this machine and Michael's standing instructions to
Muse that do not apply to other agents. Other agents (e.g. Cursor Cloud)
should follow `AGENTS.md` only.

## Working rhythm with Michael on this repo

- Commit, push, and deploy each change as it is made — one self-contained
  change at a time, not batched. (Michael's standing instruction to Muse
  for this repo.)
- Flighty imports: show Michael the flight diff and get his OK before
  committing. Flighty exports have included friends' and family members'
  flights that are not his (Nov 2026: seven flights in one export), so
  never commit an import on the export alone.

## SSH, git pushes, and deploys

- Direct SSH egress from this VM goes through a proxy config in
  `~/.ssh/config` (SSH-over-443). Push with the SSH command passed
  per-invocation:

  ```bash
  GIT_SSH_COMMAND="ssh -F /home/hatch/.ssh/config -i /home/hatch/.ssh/id_ed25519 -o IdentitiesOnly=yes" git push origin main
  ```

  Repo-level `core.sshCommand` does not persist here — a guard rewrites
  `.git/config` and drops keys git did not write itself — and plain pushes
  fail with "Host key verification failed".
- The VM's ed25519 key is a GitHub deploy key with write access on this
  repo and an SFTP key on Michael's NearlyFreeSpeech profile. It cannot
  open PRs (`gh` is installed but not logged in); push the branch and give
  Michael the GitHub compare URL instead.
- Michael has authorized Muse to run `./deploy.sh` when he asks. (The
  "tell the human to run it" guidance in `AGENTS.md` applies to other
  environments.) On this VM the deploy needs:

  ```bash
  RSYNC_RSH="ssh -F /home/hatch/.ssh/config -i /home/hatch/.ssh/id_ed25519 -o IdentitiesOnly=yes"
  PATH="$HOME/.local/bin:$PATH"   # zola 0.23.6 lives in ~/.local/bin
  ```

## Post-deploy verification (NearlyFreeSpeech)

- This VM's umask makes build output 2770 dirs / 660 files, so **new**
  paths deployed from here return 403 until fixed: `chmod -R a+rX` the new
  paths on the server after deploying. A checksum dry-run does not catch
  this — always verify new URLs over HTTP.
- Right after a deploy, a plain fetch can return a stale cached copy.
  Verify live pages with a `Cache-Control: no-cache` fetch plus a
  cache-buster query parameter, and compare against the local build.

## Playwright screenshots on this VM

- Pin the version: `npx -y playwright@1.65.0 screenshot …` (the local
  cache holds the chromium 1254 builds; unpinned latest wants a different
  build and fails).
- The screenshot CLI needs the chromium **headless-shell** build, which
  can be missing even when full chromium is installed. Symptom: the
  "please run npx playwright install" banner prints and no file is
  written. Fix with `npx -y playwright@1.65.0 install --only-shell
  chromium`, or drive the full chromium build via `executable_path`
  (e.g. Python playwright in a venv pointing at
  `~/.cache/ms-playwright/chromium-1254/chrome-linux64/chrome`).

## Starbucks refreshes: prefer the browser

- When a signed-in web browser is available, prefer it over
  `scripts/starbucks_fetch.py`: read `/account/history` and each
  "View receipt" dialog, write a receipts JSON, merge it with
  `scripts/starbucks_merge_receipts.py`, then run
  `scripts/starbucks_import.py` and `scripts/render_starbucks_map.py`.
  (Michael's standing preference, Dec 18, 2026.)
- Why not the fetch script: it is not friendly to run yet — it needs the
  session cookie hand-maintained in repo-root `get-transaction-history.sh`
  (never execute that file) and private CIR artifacts. Making it friendlier
  is known future work; do not take it on unasked.
- `scripts/starbucks_browser_fetch.py` assumes browser-use and the
  Bitwarden CLI, which are not installed in this environment. The
  Starbucks login here is kept in Muse's Secure Vault instead.
