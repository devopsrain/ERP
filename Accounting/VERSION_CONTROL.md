# Version control

How versions and git history are kept for this repository. It holds two
products that are released separately.

## Version numbers

| Product | Version file | Changelog | Git tag |
|---|---|---|---|
| EBMS | `web/VERSION` (plus `CURRENT_RELEASE` in `web/version_data_store.py`) | `web/CHANGELOG.md` | `ebms-vX.Y.Z` |
| risk-sim | `risk-sim/app/VERSION` | `risk-sim/CHANGELOG.md` | `risk-sim-vX.Y.Z` |

Both use MAJOR.MINOR.PATCH:

- MAJOR: a breaking change (database schema without migration, API or file format).
- MINOR: a new module, page, endpoint or job step.
- PATCH: a fix, wording or pricing change with no new behaviour.

To release: change the version file, add an entry at the top of the changelog,
run the tests (they fail when the two disagree), commit, tag, push.

```bash
git add -A
git commit -m "risk-sim 1.3.0: paper-trading simulation, version file"
git tag risk-sim-v1.3.0
git push origin main --tags
```

The running version is visible at `/api/v1/version` (risk-sim, also in the
dashboard footer) and in the page footer (EBMS).

## One-time setup: connect this Windows folder to Azure DevOps

The folder has been initialised with `git init` (branch `main`, no commits, no
remote). To attach it to the existing repository without losing local work:

```bash
cd c:/Users/fde/AzureDevops/Accounting
git config user.name  "<name for this project>"
git config user.email "<email for this project>"     # repo-local, not --global
git remote add origin <Azure DevOps repository URL>
git fetch origin
git reset --mixed origin/main    # keeps every local file; only moves the history pointer
git status                       # now shows exactly what differs from the server copy
```

Review `git status` / `git diff` before the first commit: anything listed is a
difference between this folder and the repository.

## Daily workflow

1. Work on a branch for anything larger than a one-line fix: `git switch -c <topic>`.
2. Commit small, with a message that says what changed and why.
3. Merge to `main`, bump the version and changelog, tag, push.
4. On the server: `bash deploy/update.sh` (EBMS) or `bash deploy/update-risksim.sh` (risk-sim).
   Both run `git pull --ff-only`; never edit tracked files on the server.

## Never commit

- `.env` files, `docker-compose.override.yml`, AWS or Telegram credentials, Nextcloud `.env`
  (all covered by `.gitignore`; check `git status` if in doubt).
- Real passwords in scripts. Use a placeholder and set the value on the server.
- Customer names or customer documents.
