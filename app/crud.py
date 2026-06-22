"""Data-access helpers (CRUD) built on top of SQLAlchemy sessions.

Functions here take an explicit ``Session`` so the UI layer fully controls
transaction boundaries. They never touch Qt, keeping GUI and DB logic separate.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable, Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from .models import (
    AppSetting,
    Collocation,
    Entry,
    EntrySourceSentence,
    ExampleSentence,
    ReviewLog,
    ReviewState,
    Source,
    SourceSentence,
    Synonym,
)
from .schemas import ItemSchema, SourceSentenceSchema

# ---------------------------------------------------------------------------
# Entry queries
# ---------------------------------------------------------------------------

_ENTRY_LOADERS = (
    selectinload(Entry.synonyms),
    selectinload(Entry.collocations),
    selectinload(Entry.examples),
    selectinload(Entry.review_state),
    selectinload(Entry.source_links).selectinload(EntrySourceSentence.source_sentence),
)


def get_entry(session: Session, entry_id: int) -> Entry | None:
    stmt = select(Entry).where(Entry.id == entry_id).options(*_ENTRY_LOADERS)
    return session.execute(stmt).scalar_one_or_none()


def find_entry_by_text(session: Session, text: str) -> Entry | None:
    stmt = (
        select(Entry)
        .where(func.lower(Entry.text) == text.strip().lower())
        .options(*_ENTRY_LOADERS)
    )
    return session.execute(stmt).scalars().first()


def list_entries(
    session: Session,
    *,
    search: str = "",
    topic: str = "",
    difficulty: str = "",
    entry_type: str = "",
    source_type: str = "",
    limit: int | None = None,
    offset: int = 0,
) -> list[Entry]:
    stmt = select(Entry).options(*_ENTRY_LOADERS)
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Entry.text.ilike(like),
                Entry.meaning_cn.ilike(like),
                Entry.meaning_en.ilike(like),
            )
        )
    if topic:
        stmt = stmt.where(Entry.topic.ilike(f"%{topic}%"))
    if difficulty:
        stmt = stmt.where(Entry.difficulty == difficulty)
    if entry_type:
        stmt = stmt.where(Entry.entry_type == entry_type)
    if source_type:
        stmt = stmt.where(Entry.source_type == source_type)
    stmt = stmt.order_by(Entry.created_at.desc(), Entry.id.desc())
    if limit is not None:
        stmt = stmt.limit(limit).offset(offset)
    return list(session.execute(stmt).scalars().all())


def count_entries(session: Session) -> int:
    return session.scalar(select(func.count(Entry.id))) or 0


def count_by_source_type(session: Session, source_type: str) -> int:
    return session.scalar(
        select(func.count(Entry.id)).where(Entry.source_type == source_type)
    ) or 0


def topic_counts(session: Session) -> list[tuple[str, int]]:
    rows = session.execute(
        select(Entry.topic, func.count(Entry.id))
        .where(Entry.topic != "")
        .group_by(Entry.topic)
        .order_by(func.count(Entry.id).desc())
    ).all()
    return [(t or "", c) for t, c in rows]


def difficulty_counts(session: Session) -> list[tuple[str, int]]:
    rows = session.execute(
        select(Entry.difficulty, func.count(Entry.id))
        .group_by(Entry.difficulty)
        .order_by(func.count(Entry.id).desc())
    ).all()
    return [(d or "", c) for d, c in rows]


def recent_entries(session: Session, limit: int = 8) -> list[Entry]:
    stmt = (
        select(Entry)
        .options(selectinload(Entry.review_state))
        .order_by(Entry.created_at.desc(), Entry.id.desc())
        .limit(limit)
    )
    return list(session.execute(stmt).scalars().all())


def entries_for_topic(session: Session, topic: str) -> list[Entry]:
    stmt = (
        select(Entry)
        .where(Entry.topic.ilike(f"%{topic}%"))
        .options(*_ENTRY_LOADERS)
        .order_by(Entry.text.asc())
    )
    return list(session.execute(stmt).scalars().all())


# ---------------------------------------------------------------------------
# Entry creation / update
# ---------------------------------------------------------------------------


def _apply_item_relations(session: Session, entry: Entry, item: ItemSchema) -> None:
    for syn in item.synonyms:
        if syn.word:
            entry.synonyms.append(
                Synonym(synonym=syn.word, difference_note=syn.difference_note, example=syn.example)
            )
    for col in item.collocations:
        if col.phrase:
            entry.collocations.append(
                Collocation(
                    phrase=col.phrase,
                    meaning_cn=col.meaning_cn,
                    example=col.example,
                    usage_note=col.usage_note,
                )
            )
    for ex in item.examples:
        if ex.sentence:
            entry.examples.append(
                ExampleSentence(
                    sentence=ex.sentence,
                    translation_cn=ex.translation_cn,
                    ielts_context=ex.ielts_context,
                )
            )


def create_entry_from_item(
    session: Session,
    item: ItemSchema,
    *,
    source_type: str = "manual",
    source_id: int | None = None,
    raw_context: str = "",
    create_review_state: bool = True,
) -> Entry:
    """Create a fully-populated Entry from a validated ItemSchema."""
    entry = Entry(
        text=item.text,
        entry_type=item.entry_type,
        phonetic=item.phonetic,
        part_of_speech=item.part_of_speech,
        meaning_cn=item.meaning_cn,
        meaning_en=item.meaning_en,
        difficulty=item.difficulty,
        ielts_module=",".join(item.ielts_module),
        topic=", ".join(item.topics),
        source_type=source_type,
        source_id=source_id,
        raw_context=raw_context,
        memory_tip=item.memory_tip,
        is_highlighted=item.is_highlighted,
        confidence=item.confidence,
    )
    _apply_item_relations(session, entry, item)
    session.add(entry)
    session.flush()
    if create_review_state:
        ensure_review_state(session, entry.id)
    return entry


def merge_item_into_entry(session: Session, entry: Entry, item: ItemSchema) -> Entry:
    """Merge synonyms/collocations/examples from ``item`` into an existing entry.

    Scalar fields are filled in only when the existing entry is missing them.
    """
    if not entry.meaning_cn and item.meaning_cn:
        entry.meaning_cn = item.meaning_cn
    if not entry.meaning_en and item.meaning_en:
        entry.meaning_en = item.meaning_en
    if not entry.phonetic and item.phonetic:
        entry.phonetic = item.phonetic
    if not entry.part_of_speech and item.part_of_speech:
        entry.part_of_speech = item.part_of_speech
    if not entry.memory_tip and item.memory_tip:
        entry.memory_tip = item.memory_tip
    if not entry.topic and item.topics:
        entry.topic = ", ".join(item.topics)

    existing_syn = {s.synonym.lower() for s in entry.synonyms}
    for syn in item.synonyms:
        if syn.word and syn.word.lower() not in existing_syn:
            entry.synonyms.append(
                Synonym(synonym=syn.word, difference_note=syn.difference_note, example=syn.example)
            )
    existing_col = {c.phrase.lower() for c in entry.collocations}
    for col in item.collocations:
        if col.phrase and col.phrase.lower() not in existing_col:
            entry.collocations.append(
                Collocation(
                    phrase=col.phrase,
                    meaning_cn=col.meaning_cn,
                    example=col.example,
                    usage_note=col.usage_note,
                )
            )
    existing_ex = {e.sentence.lower() for e in entry.examples}
    for ex in item.examples:
        if ex.sentence and ex.sentence.lower() not in existing_ex:
            entry.examples.append(
                ExampleSentence(
                    sentence=ex.sentence,
                    translation_cn=ex.translation_cn,
                    ielts_context=ex.ielts_context,
                )
            )
    session.flush()
    return entry


def update_entry_fields(session: Session, entry_id: int, **fields) -> Entry | None:
    entry = get_entry(session, entry_id)
    if entry is None:
        return None
    for key, value in fields.items():
        if hasattr(entry, key):
            setattr(entry, key, value)
    session.flush()
    return entry


def replace_relations(
    session: Session,
    entry: Entry,
    *,
    synonyms: Iterable[dict] | None = None,
    collocations: Iterable[dict] | None = None,
    examples: Iterable[dict] | None = None,
) -> None:
    """Replace an entry's child relations wholesale (used by the detail editor)."""
    if synonyms is not None:
        entry.synonyms.clear()
        for s in synonyms:
            if s.get("synonym"):
                entry.synonyms.append(Synonym(**s))
    if collocations is not None:
        entry.collocations.clear()
        for c in collocations:
            if c.get("phrase"):
                entry.collocations.append(Collocation(**c))
    if examples is not None:
        entry.examples.clear()
        for e in examples:
            if e.get("sentence"):
                entry.examples.append(ExampleSentence(**e))
    session.flush()


def delete_entry(session: Session, entry_id: int) -> bool:
    entry = session.get(Entry, entry_id)
    if entry is None:
        return False
    session.delete(entry)
    return True


def delete_entries(session: Session, entry_ids: Sequence[int]) -> int:
    count = 0
    for eid in entry_ids:
        if delete_entry(session, eid):
            count += 1
    return count


def set_topic_for_entries(session: Session, entry_ids: Sequence[int], topic: str) -> int:
    count = 0
    for eid in entry_ids:
        entry = session.get(Entry, eid)
        if entry is not None:
            entry.topic = topic
            count += 1
    session.flush()
    return count


# ---------------------------------------------------------------------------
# Sources / source sentences
# ---------------------------------------------------------------------------


def create_source(
    session: Session, *, source_type: str, file_path: str = "", raw_text: str = "",
    ai_cleaned_text: str = "",
) -> Source:
    source = Source(
        source_type=source_type,
        file_path=file_path,
        raw_text=raw_text,
        ai_cleaned_text=ai_cleaned_text,
    )
    session.add(source)
    session.flush()
    return source


def get_or_create_source_sentence(
    session: Session, data: SourceSentenceSchema
) -> SourceSentence:
    existing = session.execute(
        select(SourceSentence).where(SourceSentence.sentence == data.sentence)
    ).scalars().first()
    if existing:
        return existing
    ss = SourceSentence(
        sentence=data.sentence,
        translation_cn=data.translation_cn,
        topic=data.topic,
        ielts_context=data.ielts_context,
    )
    session.add(ss)
    session.flush()
    return ss


def link_entry_to_source_sentence(
    session: Session, entry_id: int, source_sentence_id: int
) -> None:
    exists = session.execute(
        select(EntrySourceSentence).where(
            EntrySourceSentence.entry_id == entry_id,
            EntrySourceSentence.source_sentence_id == source_sentence_id,
        )
    ).scalars().first()
    if not exists:
        session.add(
            EntrySourceSentence(entry_id=entry_id, source_sentence_id=source_sentence_id)
        )
        session.flush()


# ---------------------------------------------------------------------------
# Review state
# ---------------------------------------------------------------------------


def ensure_review_state(session: Session, entry_id: int) -> ReviewState:
    state = session.execute(
        select(ReviewState).where(ReviewState.entry_id == entry_id)
    ).scalars().first()
    if state is None:
        state = ReviewState(entry_id=entry_id, due_date=datetime.now())
        session.add(state)
        session.flush()
    return state


def add_review_log(session: Session, entry_id: int, review_mode: str, score: int) -> ReviewLog:
    log = ReviewLog(entry_id=entry_id, review_mode=review_mode, score=score)
    session.add(log)
    session.flush()
    return log


# ---------------------------------------------------------------------------
# App settings (key/value)
# ---------------------------------------------------------------------------


def get_setting(session: Session, key: str, default: str = "") -> str:
    row = session.execute(
        select(AppSetting).where(AppSetting.key == key)
    ).scalars().first()
    return row.value if row else default


def set_setting(session: Session, key: str, value: str) -> None:
    row = session.execute(
        select(AppSetting).where(AppSetting.key == key)
    ).scalars().first()
    if row:
        row.value = value
    else:
        session.add(AppSetting(key=key, value=value))
    session.flush()


def all_settings(session: Session) -> dict[str, str]:
    rows = session.execute(select(AppSetting)).scalars().all()
    return {r.key: r.value for r in rows}
