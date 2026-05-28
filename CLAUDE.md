# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A Python job-posting alert bot that scrapes Sejong-area public-sector hiring boards (currently 세종시설관리공단 / 세종도시교통공사) on a schedule and notifies Discord and/or Telegram when new posts appear. Designed to run as a GitHub Actions cron job, with state persisted to a GitHub Gist so the workflow stays stateless. A local mode exists for development.

There are no tests, no linter config, and no build step — it's a small script-style codebase.

## Common commands

```bash
# Setup
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Running (local mode → reads/writes ./seen_posts.json)
python main.py            # scheduler loop, CHECK_INTERVAL seconds between runs
python main.py --once     # single check, what GitHub Actions runs
python main.py --debug    # crawl and print parsed rows, no notifications, no state writes
python main.py --test     # send a fake post through the configured notifier
python main.py --reset    # wipe the seen-IDs store

# Run a single parser standalone (handy when iterating on selectors)
python scraper.py
```

`config.py` reads everything from env vars first (`DISCORD_WEBHOOK_URL`, `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID`, `NOTIFICATION_CHANNEL`, `STORAGE_MODE`, `GIST_ID`, `GH_TOKEN`). For local runs, exporting them in the shell is preferred over editing `config.py`.

## Architecture

Five modules, each with a single job. The dependency graph is linear: `main` → (`scraper`, `storage`, `notifier`) → `config`.

- **`scraper.py`** — Fetches HTML and parses each board into `JobPost` dataclasses. Parsers live in a `PARSERS` dict keyed by the `parser` field of `config.SITES`; `get_latest_posts_for_site()` dispatches through it. Each parser returns `List[JobPost]` and is responsible for extracting a stable `post_id` (the dedup key) — `parse_sjfmc` pulls `nttId` from eGovFrame links, `parse_sctc` pulls the `BBSW…` segment. The sjfmc parser is intentionally defensive with a 4-strategy table-finding fallback because the source markup is fragile.
- **`storage.py`** — Tracks seen `post_id`s. Two backends behind one interface (`load_seen_ids` / `save_seen_ids`), selected by `STORAGE_MODE`: `local` writes `seen_posts.json`, `gist` PATCHes a single Gist file via the GitHub API. **First-run behavior is load-bearing**: if the store is empty, `filter_new_posts` saves the current snapshot and returns `[]` — no notifications fire. This is why a fresh Gist must contain `{}` (not be empty), and why `--reset` followed by a run is silent by design.
- **`notifier.py`** — Sends one Discord embed or one Telegram HTML message per new post. `NOTIFICATION_CHANNEL` of `discord`, `telegram`, or `both` toggles the dispatch in `send_notification`.
- **`main.py`** — CLI entrypoint and scheduler. The scheduler loop is only used in local long-running mode; GitHub Actions always uses `--once`.
- **`config.py`** — Env-var-first configuration. The `SITES` list is the source of truth for which boards get scraped.

## How GitHub Actions runs this

`.github/workflows/job_check.yml` runs `python main.py --once` on cron with `STORAGE_MODE=gist` and the three secrets (`DISCORD_WEBHOOK_URL`, `GIST_ID`, `GH_TOKEN`) injected as env vars. The cron is in UTC — KST = UTC+9. The workflow has no caching and no artifact upload; all persistence flows through the Gist.

## Adding a new site

1. Write `parse_<name>(html, site_name) -> List[JobPost]` in `scraper.py`. Make sure `post_id` is stable across re-renders of the source page (avoid row indexes, prefer ID parameters from URLs).
2. Register it in the `PARSERS` dict.
3. Append `{"name": ..., "url": ..., "parser": "<name>"}` to `SITES` in `config.py`.
4. Verify with `python main.py --debug` before committing — first prod run will silently absorb the new site's current posts as "already seen".

## Gotchas

- `STORAGE_MODE` defaults to `local`. The Actions workflow sets it to `gist` explicitly; if you add a new workflow, do the same or it will write to a non-existent local file in the runner.
- HTML parsing is fragile by nature. When a parser starts returning 0 rows, the source site usually changed markup — fix selectors in `scraper.py`, don't paper over it in `storage.py`.
- The Gist must be initialized with `{}` (not empty content) before the first run, or `_load_gist` falls back to an empty set and the run becomes a "first run" that swallows all current posts as seen.
