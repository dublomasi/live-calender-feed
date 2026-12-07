# Taamoul Live Calendar

A small, self-updating iCalendar (`.ics`) feed. A Python script reads a list of
interest categories from `interests.json`, writes one event per category into
`live_calendar.ics`, and a GitHub Actions workflow regenerates and commits that
file every 5 hours. Any calendar app that supports URL subscriptions can follow
the feed and pick up changes automatically.

> **Current status:** the generator produces **placeholder events** (one test
> event per category, on consecutive days at 10:00–11:00 UTC, location
> "Dubai, UAE"). It does not yet fetch real events from any source. The
> workflow already passes an `OPENAI_API_KEY` secret and `requirements.txt`
> lists OpenAI/Google packages for planned future use, but the current script
> does not call them.

## Repository layout

| File | What it is |
| --- | --- |
| `auto_generate_calendar.py` | The calendar generator. This is the script the workflow runs. |
| `generate_calendar.py` | Despite its `.py` name, this file currently contains a copy of a GitHub Actions workflow (YAML), not Python. Running it with `python` fails. See [Known issues](#known-issues). |
| `interests.json` | The list of categories to create events for. |
| `live_calendar.ics` | The generated feed. Overwritten on every run; do not edit by hand. |
| `requirements.txt` | Python dependencies installed by the workflow. |
| `.github/workflows/update_calendar.yml` | The scheduled workflow that regenerates and commits the feed. |

## Subscribe to the feed

Feed URL:

```
https://raw.githubusercontent.com/dublomasi/live-calender-feed/main/live_calendar.ics
```

Add it as a **subscription** (not a one-time import), so your app keeps
refreshing it:

- **Google Calendar (web):** Other calendars → **+** → **From URL** → paste the
  URL → **Add calendar**. Google refreshes subscribed calendars on its own
  schedule, which can take several hours.
- **Apple Calendar (macOS):** File → **New Calendar Subscription…** → paste the
  URL → choose an auto-refresh interval.
- **iPhone / iPad:** Settings → Calendar → Accounts → Add Account → Other →
  **Add Subscribed Calendar** → paste the URL.
- **Outlook:** Add calendar → **Subscribe from web** → paste the URL.

Because the feed is served from the repository's `main` branch, the repository
must stay public for these URLs to work.

## Run it locally

Requirements: Python 3.11 (the version the workflow uses; newer versions also
work).

```bash
git clone https://github.com/dublomasi/live-calender-feed.git
cd live-calender-feed

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python auto_generate_calendar.py
```

The script must be run from the repository root, because it opens
`interests.json` and writes `live_calendar.ics` using relative paths. On
success it prints `✅ تم إنشاء ملف التقويم بنجاح.` ("Calendar file created
successfully") and overwrites `live_calendar.ics`.

The current script only uses the Python standard library, so it also runs
without installing `requirements.txt`. The listed packages are:

- `requests`, `ics`: general-purpose, installed for upcoming fetching and
  calendar-building work.
- `openai`, `google-auth`, `google-auth-oauthlib`, `google-auth-httplib2`,
  `google-api-python-client`: optional, for future OpenAI or Google
  integration.

## Configure your interests

Edit `interests.json`. It must contain a `categories` array of strings:

```json
{
  "categories": [
    "meditation",
    "art",
    "aviation",
    "exhibitions",
    "luxury",
    "pets_uae",
    "comedy_uae",
    "comedy_gcc",
    "exhibitions_uae"
  ]
}
```

For each category, in order, the generator creates one event:

| Field | Value |
| --- | --- |
| Date | Today + N days, where N is the category's position (0 for the first) |
| Time | 10:00–11:00 UTC |
| Title | `📌 حدث <category>` ("Event: <category>") |
| Description | A test note naming the category |
| Location | Dubai, UAE |
| UID | `event-<N+1>@taamoul.com` |

Adding, removing or reordering categories changes the events and their dates
on the next run. Commit the change to `main` and the next scheduled run (or a
manual run) publishes it.

## Automatic updates (GitHub Actions)

`.github/workflows/update_calendar.yml` ("Auto Update Calendar") runs:

- on a schedule, `cron: '0 */5 * * *'`: at minute 0 of every 5th hour UTC
  (00:00, 05:00, 10:00, 15:00, 20:00). GitHub may delay scheduled runs at busy
  times.
- on demand, from the **Actions** tab → **Auto Update Calendar** →
  **Run workflow** (`workflow_dispatch`).

Each run:

1. Checks out the repository.
2. Sets up Python 3.11.
3. Installs `requirements.txt` (`|| true`, so an install failure does not stop
   the run).
4. Runs `python auto_generate_calendar.py` with the `OPENAI_API_KEY` secret in
   the environment (unused by the current script).
5. Commits `live_calendar.ics` as `YousefBot` with the message
   `🗓️ Auto-update calendar file [skip ci]` and runs `git push --force`. If
   nothing changed it prints `No changes`.
6. Prints the raw feed URL.

### Setup notes

- **Workflow permissions:** the job pushes with the default `GITHUB_TOKEN`, so
  under Settings → Actions → General → **Workflow permissions**, choose
  **Read and write permissions**.
- **`OPENAI_API_KEY` secret:** optional today. Add it under Settings → Secrets
  and variables → Actions only once the script starts using OpenAI.
- **Force push:** the workflow pushes with `--force`. If someone pushes to
  `main` while a run is in progress, that push can be overwritten. Avoid
  committing to `main` near the scheduled times, or change the step to a plain
  `git push` after a `git pull --rebase`.
- **History growth:** every run creates a commit (the `DTSTAMP` and dates
  change daily), so expect about 5 bot commits a day.

## Known issues

- `generate_calendar.py` contains YAML workflow text instead of Python. The
  working generator is `auto_generate_calendar.py`. The two files' contents
  look swapped at some point; `generate_calendar.py` can be deleted or replaced
  with the generator code.
- Event times are written with a `Z` (UTC) suffix but are fixed at 10:00 UTC,
  which is 14:00 in Dubai (UTC+4).
- `datetime.utcnow()` is deprecated in Python 3.12+ and prints a
  `DeprecationWarning`; the script still runs.
- Events are placeholders, not real listings.
