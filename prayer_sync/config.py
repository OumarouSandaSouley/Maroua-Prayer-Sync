"""Configuration validée de la synchronisation."""

import json
import os
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo

PRAYERS = ("Fajr", "Dhuhr", "Asr", "Maghrib", "Isha")
TIMEZONE = "Africa/Douala"
LATITUDE = 10.5910
LONGITUDE = 14.3159
METHOD = 3  # Muslim World League
SCHOOL = 0  # Standard
ZONE = ZoneInfo(TIMEZONE)


@dataclass(frozen=True)
class Config:
    duration_minutes: int = 15
    offsets: dict[str, int] = field(default_factory=lambda: dict.fromkeys(PRAYERS, 0))

    @classmethod
    def from_env(cls) -> "Config":
        try:
            duration = int(os.getenv("PRAYER_DURATION_MINUTES", "15"))
            overrides = json.loads(os.getenv("PRAYER_OFFSETS_JSON", "{}"))
        except (ValueError, TypeError) as exc:
            raise ValueError("Durée ou JSON des décalages invalide") from exc
        if duration <= 0:
            raise ValueError("La durée doit être positive")
        if not isinstance(overrides, dict) or set(overrides) - set(PRAYERS):
            raise ValueError("Les décalages doivent être un objet JSON avec des noms de prières valides")
        if any(type(value) is not int for value in overrides.values()):
            raise ValueError("Chaque décalage doit être un nombre entier de minutes")
        return cls(duration, {name: overrides.get(name, 0) for name in PRAYERS})
