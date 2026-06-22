"""Tests for the SM-2 scheduler and review flow."""

from __future__ import annotations

from types import SimpleNamespace

from app import crud, review_service
from app.review_service import MODE_EN_TO_CN, compute_schedule
from app.schemas import ItemSchema


def _state(**kw):
    base = dict(ease_factor=2.5, interval_days=0, repetitions=0, lapses=0, mastery_level=0)
    base.update(kw)
    return SimpleNamespace(**base)


def test_score_zero_resets_and_increases_lapses():
    r = compute_schedule(_state(interval_days=10, repetitions=4), 0)
    assert r.interval_days == 1
    assert r.lapses == 1
    assert r.repetitions == 0
    assert r.ease_factor < 2.5


def test_score_one_keeps_min_interval():
    r = compute_schedule(_state(interval_days=0), 1)
    assert r.interval_days == 1
    assert r.repetitions == 1
    assert r.ease_factor <= 2.5


def test_score_two_doubles_interval():
    r = compute_schedule(_state(interval_days=3), 2)
    assert r.interval_days == 6
    assert r.mastery_level == 1


def test_score_three_triples_interval_and_raises_ease():
    r = compute_schedule(_state(interval_days=3, ease_factor=2.5), 3)
    assert r.interval_days == 9
    assert r.ease_factor > 2.5
    assert r.mastery_level == 1


def test_ease_never_below_floor():
    state = _state(ease_factor=1.3)
    r = compute_schedule(state, 0)
    assert r.ease_factor >= 1.3


def test_apply_review_writes_log_and_state(db):
    with db.session_scope() as s:
        e = crud.create_entry_from_item(s, ItemSchema(text="resilience", meaning_cn="韧性"))
        s.commit()
        eid = e.id
    with db.session_scope() as s:
        state = review_service.apply_review(s, eid, 3, MODE_EN_TO_CN)
        s.commit()
        assert state.repetitions == 1
        assert state.last_reviewed_at is not None
    with db.session_scope() as s:
        from app.models import ReviewLog
        logs = s.query(ReviewLog).filter_by(entry_id=eid).all()
        assert len(logs) == 1
        assert logs[0].score == 3


def test_due_entries_includes_new(db):
    with db.session_scope() as s:
        crud.create_entry_from_item(s, ItemSchema(text="endeavour", meaning_cn="努力"))
        s.commit()
    with db.session_scope() as s:
        due = review_service.due_entries(s)
        assert len(due) == 1
        assert review_service.count_due_today(s) == 1
