"""SQLAlchemy ORM models for IELTS Vocabulary Studio."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Declarative base for all models."""


class Entry(Base):
    """A vocabulary entry: a word, phrase, or sentence."""

    __tablename__ = "entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    text: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    entry_type: Mapped[str] = mapped_column(String(16), default="word")  # word/phrase/sentence
    phonetic: Mapped[str] = mapped_column(String(128), default="")
    language: Mapped[str] = mapped_column(String(8), default="en")
    part_of_speech: Mapped[str] = mapped_column(String(64), default="")
    meaning_cn: Mapped[str] = mapped_column(Text, default="")
    meaning_en: Mapped[str] = mapped_column(Text, default="")
    pronunciation: Mapped[str] = mapped_column(String(256), default="")  # reserved
    difficulty: Mapped[str] = mapped_column(String(16), default="intermediate")
    ielts_module: Mapped[str] = mapped_column(String(64), default="all")  # comma-joined
    topic: Mapped[str] = mapped_column(String(128), default="")
    source_type: Mapped[str] = mapped_column(String(16), default="manual")
    source_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("sources.id"), nullable=True)
    raw_context: Mapped[str] = mapped_column(Text, default="")
    memory_tip: Mapped[str] = mapped_column(Text, default="")
    is_highlighted: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    review_priority: Mapped[int] = mapped_column(Integer, default=0)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now()
    )

    synonyms: Mapped[list["Synonym"]] = relationship(
        back_populates="entry", cascade="all, delete-orphan"
    )
    collocations: Mapped[list["Collocation"]] = relationship(
        back_populates="entry", cascade="all, delete-orphan"
    )
    examples: Mapped[list["ExampleSentence"]] = relationship(
        back_populates="entry", cascade="all, delete-orphan"
    )
    review_state: Mapped["ReviewState | None"] = relationship(
        back_populates="entry", cascade="all, delete-orphan", uselist=False
    )
    source: Mapped["Source | None"] = relationship(back_populates="entries")
    source_links: Mapped[list["EntrySourceSentence"]] = relationship(
        back_populates="entry", cascade="all, delete-orphan"
    )


class Synonym(Base):
    __tablename__ = "synonyms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("entries.id", ondelete="CASCADE"))
    synonym: Mapped[str] = mapped_column(String(256), default="")
    difference_note: Mapped[str] = mapped_column(Text, default="")
    example: Mapped[str] = mapped_column(Text, default="")

    entry: Mapped[Entry] = relationship(back_populates="synonyms")


class Collocation(Base):
    __tablename__ = "collocations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("entries.id", ondelete="CASCADE"))
    phrase: Mapped[str] = mapped_column(String(256), default="")
    meaning_cn: Mapped[str] = mapped_column(Text, default="")
    example: Mapped[str] = mapped_column(Text, default="")
    usage_note: Mapped[str] = mapped_column(Text, default="")

    entry: Mapped[Entry] = relationship(back_populates="collocations")


class ExampleSentence(Base):
    __tablename__ = "example_sentences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("entries.id", ondelete="CASCADE"))
    sentence: Mapped[str] = mapped_column(Text, default="")
    translation_cn: Mapped[str] = mapped_column(Text, default="")
    ielts_context: Mapped[str] = mapped_column(String(128), default="")

    entry: Mapped[Entry] = relationship(back_populates="examples")


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_type: Mapped[str] = mapped_column(String(16), default="text")
    file_path: Mapped[str] = mapped_column(String(512), default="")
    raw_text: Mapped[str] = mapped_column(Text, default="")
    ai_cleaned_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())

    entries: Mapped[list[Entry]] = relationship(back_populates="source")


class SourceSentence(Base):
    """A 'mother sentence' that entries were extracted from."""

    __tablename__ = "source_sentences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sentence: Mapped[str] = mapped_column(Text, default="")
    translation_cn: Mapped[str] = mapped_column(Text, default="")
    topic: Mapped[str] = mapped_column(String(128), default="")
    ielts_context: Mapped[str] = mapped_column(String(128), default="")
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now()
    )

    links: Mapped[list["EntrySourceSentence"]] = relationship(
        back_populates="source_sentence", cascade="all, delete-orphan"
    )


class EntrySourceSentence(Base):
    __tablename__ = "entry_source_sentences"
    __table_args__ = (UniqueConstraint("entry_id", "source_sentence_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("entries.id", ondelete="CASCADE"))
    source_sentence_id: Mapped[int] = mapped_column(
        ForeignKey("source_sentences.id", ondelete="CASCADE")
    )

    entry: Mapped[Entry] = relationship(back_populates="source_links")
    source_sentence: Mapped[SourceSentence] = relationship(back_populates="links")


class ReviewState(Base):
    __tablename__ = "review_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(
        ForeignKey("entries.id", ondelete="CASCADE"), unique=True
    )
    ease_factor: Mapped[float] = mapped_column(Float, default=2.5)
    interval_days: Mapped[int] = mapped_column(Integer, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, default=0)
    lapses: Mapped[int] = mapped_column(Integer, default=0)
    due_date: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    mastery_level: Mapped[int] = mapped_column(Integer, default=0)  # 0..5

    entry: Mapped[Entry] = relationship(back_populates="review_state")


class ReviewLog(Base):
    __tablename__ = "review_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("entries.id", ondelete="CASCADE"))
    review_mode: Mapped[str] = mapped_column(String(32), default="")
    score: Mapped[int] = mapped_column(Integer, default=0)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())


class AppSetting(Base):
    __tablename__ = "app_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    value: Mapped[str] = mapped_column(Text, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=func.now(), onupdate=func.now()
    )
