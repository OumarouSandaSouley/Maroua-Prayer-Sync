"""Point d’entrée de la synchronisation."""

import argparse
import json
import os
import re
import sys
from datetime import date, datetime, timedelta

from googleapiclient.errors import HttpError

from .aladhan import AlAdhanClient
from .calendar import event_body, google_service, sync_event
from .config import Config, ZONE
from .dates import monday_of_week


def http_error_reason(content: bytes) -> str:
    """Extraire uniquement le code de motif fourni par Google."""
    try:
        payload = json.loads(content)
        reason = payload["error"]["errors"][0]["reason"]
        if isinstance(reason, str) and re.fullmatch(r"[A-Za-z0-9_]{1,80}", reason):
            return reason
    except (ValueError, TypeError, KeyError, IndexError):
        pass
    return "indisponible"


def main() -> int:
    parser = argparse.ArgumentParser(description="Synchroniser les prières de Maroua du lundi au dimanche")
    parser.add_argument("--dry-run", action="store_true", help="Afficher les événements sans écrire dans Google Calendar")
    parser.add_argument("--start-date", type=date.fromisoformat, help="Date ISO dans la semaine à synchroniser")
    args = parser.parse_args()
    try:
        config = Config.from_env()
        calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "").strip()
        if not args.dry_run and (not calendar_id or calendar_id == "primary"):
            raise ValueError("GOOGLE_CALENDAR_ID doit désigner le calendrier secondaire")
        service = None if args.dry_run else google_service()
        reference_day = args.start_date or datetime.now(ZONE).date()
        first_day = monday_of_week(reference_day)
        print(f"Semaine du {first_day} au {first_day + timedelta(days=6)}")
        client = AlAdhanClient()
        bodies = []
        try:
            for index in range(7):
                day = first_day + timedelta(days=index)
                for name, start, end in client.events_for_day(day, config):
                    bodies.append(event_body(day, name, start, end))
        finally:
            client.close()
        # Toutes les réponses sont validées avant la première écriture.
        for body in bodies:
            if args.dry_run:
                result = "simulation"
            else:
                result = sync_event(service, calendar_id, body)
            print(f"{body['start']['dateTime']} {body['summary']} — {result}")
        print(f"{len(bodies)} événements traités.")
        return 0
    except HttpError as exc:
        reason = http_error_reason(exc.content)
        print(f"Échec de la requête Google Calendar (HTTP {exc.resp.status}, reason={reason}).", file=sys.stderr)
        return 1
    except Exception as exc:
        # Les exceptions d’authentification peuvent contenir des données sensibles.
        print(f"Échec de la synchronisation ({type(exc).__name__}). Vérifiez la configuration et les accès aux API.", file=sys.stderr)
        if isinstance(exc, ValueError):
            print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
