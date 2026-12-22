"""Client AlAdhan et conversion des horaires locaux."""

import re
from datetime import date, datetime, time, timedelta

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import Config, LATITUDE, LONGITUDE, METHOD, PRAYERS, SCHOOL, TIMEZONE, ZONE


class AlAdhanClient:
    def __init__(self) -> None:
        self.session = requests.Session()
        retries = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504),
                        allowed_methods=frozenset({"GET"}), respect_retry_after_header=True)
        self.session.mount("https://", HTTPAdapter(max_retries=retries))

    def close(self) -> None:
        self.session.close()

    def events_for_day(self, day: date, config: Config) -> list[tuple[str, datetime, datetime]]:
        url = f"https://api.aladhan.com/v1/timings/{day:%d-%m-%Y}"
        response = self.session.get(url, params={"latitude": LATITUDE, "longitude": LONGITUDE,
                                    "method": METHOD, "school": SCHOOL, "timezonestring": TIMEZONE}, timeout=20)
        response.raise_for_status()
        payload = response.json()
        if payload.get("code") != 200:
            raise ValueError(f"Réponse AlAdhan invalide pour {day}")
        data = payload["data"]
        returned_day = datetime.strptime(data["date"]["gregorian"]["date"], "%d-%m-%Y").date()
        if returned_day != day:
            raise ValueError(f"Date AlAdhan inattendue pour {day}")
        events = []
        for name in PRAYERS:
            # AlAdhan peut ajouter une indication de fuseau entre parenthèses.
            match = re.fullmatch(r"(\d{2}:\d{2})(?:\s*\([^)]*\))?", data["timings"][name].strip())
            if not match:
                raise ValueError(f"Horaire AlAdhan invalide pour {name} le {day}")
            local_time = time.fromisoformat(match.group(1))
            start = datetime.combine(day, local_time, tzinfo=ZONE) + timedelta(minutes=config.offsets[name])
            events.append((name, start, start + timedelta(minutes=config.duration_minutes)))
        return events
