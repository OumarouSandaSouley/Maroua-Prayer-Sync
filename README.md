# Maroua Prayer Times to Google Calendar

This program retrieves AlAdhan times for Fajr, Dhuhr, Asr, Maghrib and Isha in Maroua (10.5910, 14.3159). It syncs Monday through Sunday of the current week in the `Africa/Douala` time zone, using the MWL method (3) and the standard school for Asr (0). AlAdhan recalculates the times each day to account for seasonal changes. They may differ from times observed by a local mosque.

## Local installation

GitHub Actions uses Python 3.12. From the project root, create a virtual environment.

```sh
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on Linux/macOS, then run the following commands.

```sh
python -m pip install -r requirements.txt
python -m prayer_sync --dry-run
python -m unittest discover -s tests -v
```

The dry run calls AlAdhan and displays 35 events without accessing Google. Use `--start-date 2027-01-01` to select the week containing that date for a one-off run. The week always starts on Monday.

## Google Cloud and Calendar setup

1. In [Google Cloud Console](https://console.cloud.google.com/), create or select a project and enable **Google Calendar API** under APIs & Services.
2. Under **IAM & Admin > Service Accounts**, create a service account. In its keys section, create a JSON key if your organization allows it. Keep the file in a private location.
3. In Google Calendar, create a secondary calendar dedicated to prayers. In its sharing settings, add the service account email (`client_email` in the JSON) with **Make changes to events** permission. If sharing is blocked, check your organization's policies with its administrator.
4. In the calendar settings, copy the **Calendar ID**. Use it as `GOOGLE_CALENDAR_ID`.

For a local run, set `GOOGLE_SERVICE_ACCOUNT_JSON` to the full contents of the JSON file and `GOOGLE_CALENDAR_ID` to the calendar ID. Never publish the key or place it in the repository. Then run `python -m prayer_sync`. The program does not use domain-wide delegation.

## GitHub Actions

In the repository's **Settings > Secrets and variables > Actions**, add the `GOOGLE_SERVICE_ACCOUNT_JSON` secret containing the full JSON and the `GOOGLE_CALENDAR_ID` variable containing the calendar ID. The following variables are optional.

| Variable | Default | Effect |
| --- | --- | --- |
| `PRAYER_DURATION_MINUTES` | `15` | Positive duration of each event in minutes |
| `PRAYER_OFFSETS_JSON` | `{}` | Integer offsets in minutes, for example `{"Fajr": -5, "Isha": 3}` |

The same environment variables work locally. Accepted names are `Fajr`, `Dhuhr`, `Asr`, `Maghrib` and `Isha`. A negative value moves the event earlier. Offsets are applied after the AlAdhan calculation.

The `.github/workflows/prayer-sync.yml` workflow runs every Monday at 00:00 UTC, which is Monday at 01:00 in Maroua. It must be on the default branch. GitHub may delay a scheduled run. To run it immediately, open **Actions > Synchroniser les prières > Run workflow**. A manual run syncs the current Monday-to-Sunday week in Maroua.

## Synchronization and troubleshooting

Each event has a SHA-256 ID derived from the location, prayer date and prayer name. Subsequent runs update existing events, including after changes to offsets or duration. A private property identifies events managed by the script. Other events and dates outside the window are left untouched. An error after writes begin can leave the sync partially complete. Rerun the workflow to finish it.

If Google access fails, check API activation, the calendar ID and sharing with the service account. If a managed event was deleted manually, Google may retain its ID. Restore it from the trash before retrying. Check the Actions logs for AlAdhan failures or invalid configuration. The script validates all seven responses before writing to Google.

## References

- [AlAdhan API](https://aladhan.com/prayer-times-api)
- [Google Calendar API events](https://developers.google.com/workspace/calendar/api/v3/reference/events)
- [Google Calendar extended properties](https://developers.google.com/workspace/calendar/api/guides/extended-properties)
- [GitHub Actions scheduling](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#onschedule)
