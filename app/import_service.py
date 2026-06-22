"""Commit confirmed AI results into the database.

This is the bridge between the ImportReview confirmation page and the DB. It
handles duplicate detection with three strategies (skip / merge / create-new)
and always creates a ReviewState for newly committed entries.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from . import crud
from .schemas import AIResult, ItemSchema, SourceSentenceSchema

DUP_SKIP = "skip"
DUP_MERGE = "merge"
DUP_NEW = "new"


@dataclass
class ImportOutcome:
    created: int = 0
    merged: int = 0
    skipped: int = 0
    created_ids: list[int] = field(default_factory=list)

    @property
    def total_committed(self) -> int:
        return self.created + self.merged

    def summary(self) -> str:
        return (
            f"新增 {self.created} 条，合并 {self.merged} 条，跳过 {self.skipped} 条。"
        )


def find_duplicate(session: Session, item: ItemSchema):
    return crud.find_entry_by_text(session, item.text)


def commit_items(
    session: Session,
    items: list[ItemSchema],
    *,
    source_type: str = "manual",
    source_id: int | None = None,
    source_sentence: SourceSentenceSchema | None = None,
    duplicate_strategy: str = DUP_MERGE,
    raw_context: str = "",
) -> ImportOutcome:
    """Commit a list of validated items.

    ``duplicate_strategy`` decides what to do when an entry with the same text
    already exists: skip, merge relations, or create a separate new entry.
    """
    outcome = ImportOutcome()

    ss_model = None
    if source_sentence and source_sentence.sentence:
        ss_model = crud.get_or_create_source_sentence(session, source_sentence)

    for item in items:
        existing = find_duplicate(session, item)
        if existing is not None and duplicate_strategy != DUP_NEW:
            if duplicate_strategy == DUP_SKIP:
                outcome.skipped += 1
                continue
            # merge
            crud.merge_item_into_entry(session, existing, item)
            crud.ensure_review_state(session, existing.id)
            if ss_model is not None:
                crud.link_entry_to_source_sentence(session, existing.id, ss_model.id)
            outcome.merged += 1
            continue

        entry = crud.create_entry_from_item(
            session,
            item,
            source_type=source_type,
            source_id=source_id,
            raw_context=raw_context,
        )
        if ss_model is not None:
            crud.link_entry_to_source_sentence(session, entry.id, ss_model.id)
        outcome.created += 1
        outcome.created_ids.append(entry.id)

    session.commit()
    return outcome


def commit_ai_result(
    session: Session,
    result: AIResult,
    *,
    source_type: str,
    source_id: int | None = None,
    duplicate_strategy: str = DUP_MERGE,
    raw_context: str = "",
) -> ImportOutcome:
    return commit_items(
        session,
        result.items,
        source_type=source_type,
        source_id=source_id,
        source_sentence=result.source_sentence,
        duplicate_strategy=duplicate_strategy,
        raw_context=raw_context,
    )
