"""Calendrier des données de démo : tout se passe depuis le début du projet.

Les scénarios sont écrits sur un historique de `HISTORY_DAYS` « jours de démo ». Cet
historique est comprimé entre `PROJECT_START` et l'instant du seed : l'ordre des
événements est conservé, et aucune date n'est antérieure au projet ni située dans le futur.
Il faut au moins une trentaine d'heures entre les deux pour que les conversations passées
soient terminées avant les conversations actives.
"""

from datetime import datetime

from app.core.config import settings
from app.core.database import now

PROJECT_START = datetime(2026, 11, 27, 8, 0, tzinfo=settings.tz)
HISTORY_DAYS = 60


def ago(days: float) -> datetime:
    """Date située il y a `days` jours de démo (`HISTORY_DAYS` = début du projet)."""
    current = now()
    return current - (current - PROJECT_START) * (days / HISTORY_DAYS)
