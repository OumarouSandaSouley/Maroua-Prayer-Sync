"""Calcul des semaines civiles du calendrier."""

from datetime import date, timedelta


def monday_of_week(day: date) -> date:
    """Renvoyer le lundi de la semaine contenant la date donnée."""
    return day - timedelta(days=day.weekday())
