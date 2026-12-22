"""Écriture idempotente dans Google Calendar."""

import hashlib
import json
import os
from datetime import date, datetime

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .config import TIMEZONE

SOURCE = "maroua-prayers-v1"
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


def event_body(day: date, name: str, start: datetime, end: datetime) -> dict:
    # Un SHA-256 hexadécimal respecte l’alphabet base32hex accepté par Google.
    identity = f"{SOURCE}|10.5910|14.3159|{day.isoformat()}|{name}"
    event_id = hashlib.sha256(identity.encode()).hexdigest()
    return {
        "id": event_id,
        "summary": name,
        "location": "Maroua, Cameroun",
        "description": "Prière obligatoire · méthode MWL · horaires AlAdhan",
        "start": {"dateTime": start.isoformat(), "timeZone": TIMEZONE},
        "end": {"dateTime": end.isoformat(), "timeZone": TIMEZONE},
        "extendedProperties": {"private": {"source": SOURCE}},
    }


def google_service():
    raw = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON")
    if not raw:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_JSON est requis")
    try:
        info = json.loads(raw)
        credentials = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("Identifiants du compte de service invalides") from exc
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)


def sync_event(service, calendar_id: str, body: dict) -> str:
    events = service.events()
    try:
        events.insert(calendarId=calendar_id, body=body, sendUpdates="none").execute(num_retries=3)
        return "créé"
    except HttpError as exc:
        if exc.resp.status != 409:
            raise
    existing = events.get(calendarId=calendar_id, eventId=body["id"]).execute(num_retries=3)
    if existing.get("extendedProperties", {}).get("private", {}).get("source") != SOURCE:
        raise ValueError("Conflit d’identifiant avec un événement non géré par ce script")
    if existing.get("status") == "cancelled":
        raise ValueError("Événement supprimé dans Google Calendar : restaurer cet événement avant de réessayer")
    changes = {key: value for key, value in body.items() if key != "id"}
    events.patch(calendarId=calendar_id, eventId=body["id"], body=changes,
                 sendUpdates="none").execute(num_retries=3)
    return "mis à jour"
