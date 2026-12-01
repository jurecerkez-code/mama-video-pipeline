"""Greeting and question of the day (decision D13, UX_COPY_HR E2). Plain rules, no model, no network."""
from __future__ import annotations

import datetime as dt

QUESTIONS = (
    "Što si danas snimila?",
    "Što danas radimo?",
    "Kako si? Ajmo novi video.",
    "Jesi sve snimila?",
    "Što šaljemo?",
)


def greeting(now: dt.datetime) -> str:
    """Dobro jutro 05:00 to 10:59, Bok 11:00 to 17:59, Dobra večer 18:00 to 04:59."""
    h = now.hour
    if 5 <= h < 11:
        return "Dobro jutro"
    if 11 <= h < 18:
        return "Bok"
    return "Dobra večer"


def question(day: dt.date) -> str:
    """Same question all day, the next one tomorrow, in the order of UX_COPY_HR E2."""
    return QUESTIONS[day.toordinal() % len(QUESTIONS)]


def clips_label(n: int) -> str:
    """Croatian count after a number: 1 snimka, 2 snimke, 5 snimaka, 21 snimka, 12 snimaka."""
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} snimka"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"{n} snimke"
    return f"{n} snimaka"


def of_clips(n: int) -> str:
    """'od 8 snimaka', 'od 3 snimke', 'od 1 snimke' (genitive)."""
    if n % 10 == 1 and n % 100 != 11:
        return f"od {n} snimke"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return f"od {n} snimke"
    return f"od {n} snimaka"
