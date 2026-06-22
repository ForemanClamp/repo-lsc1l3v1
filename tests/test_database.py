"""Tests for database models, CRUD, and demo seeding."""

from __future__ import annotations

from app import crud, seed_demo_data
from app.schemas import ItemSchema


def test_create_and_fetch_entry(db):
    with db.session_scope() as s:
        item = ItemSchema(
            text="mitigate", part_of_speech="verb", meaning_cn="减轻；缓和",
            topics=["Environment"], difficulty="advanced",
            synonyms=[{"word": "alleviate"}],
            collocations=[{"phrase": "mitigate the impact", "meaning_cn": "减轻影响"}],
            examples=[{"sentence": "Trees help mitigate climate change."}],
        )
        entry = crud.create_entry_from_item(s, item, source_type="manual")
        s.commit()
        eid = entry.id

    with db.session_scope() as s:
        fetched = crud.get_entry(s, eid)
        assert fetched is not None
        assert fetched.text == "mitigate"
        assert fetched.topic == "Environment"
        assert len(fetched.synonyms) == 1
        assert len(fetched.collocations) == 1
        assert len(fetched.examples) == 1
        # A review state is auto-created.
        assert fetched.review_state is not None


def test_find_entry_by_text_case_insensitive(db):
    with db.session_scope() as s:
        crud.create_entry_from_item(s, ItemSchema(text="Optimism", meaning_cn="乐观"))
        s.commit()
    with db.session_scope() as s:
        assert crud.find_entry_by_text(s, "optimism") is not None
        assert crud.find_entry_by_text(s, "OPTIMISM") is not None


def test_delete_entry_cascades(db):
    with db.session_scope() as s:
        e = crud.create_entry_from_item(
            s, ItemSchema(text="conquer", meaning_cn="战胜",
                          synonyms=[{"word": "overcome"}]))
        s.commit()
        eid = e.id
    with db.session_scope() as s:
        assert crud.delete_entry(s, eid) is True
        s.commit()
    with db.session_scope() as s:
        assert crud.get_entry(s, eid) is None


def test_seed_demo_data(db):
    n = seed_demo_data.seed()
    assert n > 0
    with db.session_scope() as s:
        assert crud.count_entries(s) == n
        # demo includes the six sentence words.
        assert crud.find_entry_by_text(s, "optimism") is not None
        assert crud.find_entry_by_text(s, "mortgage") is not None
    # Seeding again is idempotent (existing texts skipped).
    n2 = seed_demo_data.seed()
    assert n2 == 0


def test_settings_kv(db):
    with db.session_scope() as s:
        crud.set_setting(s, "openai_model", "gpt-4.1-mini")
        s.commit()
    with db.session_scope() as s:
        assert crud.get_setting(s, "openai_model") == "gpt-4.1-mini"
        assert crud.get_setting(s, "missing", "default") == "default"
