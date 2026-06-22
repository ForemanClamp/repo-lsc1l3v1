"""Spaced-repetition scheduling (simplified SM-2) and review queue building."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from . import crud
from .models import Entry, ReviewState
from .utils.time_utils import add_days, end_of_today

# Review modes
MODE_EN_TO_CN = "en_to_cn"
MODE_CN_TO_EN = "cn_to_en"
MODE_CLOZE = "sentence_cloze"
MODE_SYNONYM = "synonym"
MODE_COLLOCATION = "collocation"

ALL_MODES = [MODE_EN_TO_CN, MODE_CN_TO_EN, MODE_CLOZE, MODE_SYNONYM, MODE_COLLOCATION]

MODE_LABELS = {
    MODE_EN_TO_CN: "英文回忆中文",
    MODE_CN_TO_EN: "中文回忆英文",
    MODE_CLOZE: "母句填空",
    MODE_SYNONYM: "同义替换",
    MODE_COLLOCATION: "搭配填空",
}

MIN_EASE = 1.3
MAX_MASTERY = 5


@dataclass
class ScheduleResult:
    ease_factor: float
    interval_days: int
    repetitions: int
    lapses: int
    due_date: datetime
    mastery_level: int


def compute_schedule(state: ReviewState, score: int, today: datetime | None = None) -> ScheduleResult:
    """Pure function implementing the simplified SM-2 rules.

    score: 0 = forgot, 1 = vague, 2 = remembered, 3 = mastered.
    Kept side-effect free so it is trivially unit-testable.
    """
    today = today or datetime.now()
    score = max(0, min(3, int(score)))

    ease = float(state.ease_factor or 2.5)
    interval = int(state.interval_days or 0)
    reps = int(state.repetitions or 0)
    lapses = int(state.lapses or 0)
    mastery = int(state.mastery_level or 0)

    if score == 0:
        interval = 1
        lapses += 1
        reps = 0
        ease = max(MIN_EASE, ease - 0.2)
        mastery = max(0, mastery - 1)
    elif score == 1:
        interval = max(1, interval)
        reps += 1
        ease = max(MIN_EASE, ease - 0.05)
        # mastery unchanged
    elif score == 2:
        interval = max(1, interval * 2) if interval else 1
        reps += 1
        mastery = min(MAX_MASTERY, mastery + 1)
    else:  # score == 3
        interval = max(1, interval * 3) if interval else 2
        reps += 1
        ease = ease + 0.1
        mastery = min(MAX_MASTERY, mastery + 1)

    due = add_days(today, interval)
    return ScheduleResult(
        ease_factor=round(ease, 3),
        interval_days=interval,
        repetitions=reps,
        lapses=lapses,
        due_date=due,
        mastery_level=mastery,
    )


def apply_review(session: Session, entry_id: int, score: int, mode: str) -> ReviewState:
    """Apply a review result: update ReviewState and write a ReviewLog."""
    state = crud.ensure_review_state(session, entry_id)
    result = compute_schedule(state, score)
    state.ease_factor = result.ease_factor
    state.interval_days = result.interval_days
    state.repetitions = result.repetitions
    state.lapses = result.lapses
    state.due_date = result.due_date
    state.mastery_level = result.mastery_level
    state.last_reviewed_at = datetime.now()
    crud.add_review_log(session, entry_id, mode, score)
    session.flush()
    return state


def due_entries(session: Session, limit: int | None = None) -> list[Entry]:
    """Entries whose review is due today (or overdue), or that have no state."""
    cutoff = end_of_today()
    stmt = (
        select(Entry)
        .join(ReviewState, ReviewState.entry_id == Entry.id)
        .where(ReviewState.due_date <= cutoff)
        .options(
            selectinload(Entry.synonyms),
            selectinload(Entry.collocations),
            selectinload(Entry.examples),
            selectinload(Entry.review_state),
        )
        .order_by(Entry.review_priority.desc(), ReviewState.due_date.asc())
    )
    if limit is not None:
        stmt = stmt.limit(limit)
    return list(session.execute(stmt).scalars().all())


def count_due_today(session: Session) -> int:
    cutoff = end_of_today()
    return session.scalar(
        select(crud.func.count(ReviewState.id)).where(ReviewState.due_date <= cutoff)
    ) or 0


def count_mastered(session: Session, threshold: int = 4) -> int:
    return session.scalar(
        select(crud.func.count(ReviewState.id)).where(ReviewState.mastery_level >= threshold)
    ) or 0


def choose_modes_for_entry(entry: Entry) -> list[str]:
    """Decide which review modes are valid for a given entry."""
    modes = [MODE_EN_TO_CN, MODE_CN_TO_EN]
    if entry.examples:
        modes.append(MODE_CLOZE)
    if entry.synonyms:
        modes.append(MODE_SYNONYM)
    if entry.collocations:
        modes.append(MODE_COLLOCATION)
    return modes
