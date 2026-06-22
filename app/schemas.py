"""Pydantic schemas for AI output validation and data transfer.

The AI layer always returns the same JSON shape regardless of input type
(image / sentence-breakdown / article / manual). These schemas validate that
shape and provide tolerant parsing (missing fields default sensibly) so a
slightly malformed AI response does not crash the application.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

VALID_ENTRY_TYPES = {"word", "phrase", "sentence"}
VALID_DIFFICULTY = {"basic", "intermediate", "advanced", "high_score"}
VALID_MODULES = {"writing", "speaking", "reading", "listening", "all"}
VALID_SOURCE_TYPES = {
    "vocabulary_list_image",
    "sentence_breakdown_text",
    "raw_article_text",
    "mixed_note",
    "manual_entry",
}


class SynonymSchema(BaseModel):
    word: str = ""
    difference_note: str = ""
    example: str = ""

    @field_validator("word", "difference_note", "example", mode="before")
    @classmethod
    def _coerce_str(cls, v: Any) -> str:
        return "" if v is None else str(v).strip()


class CollocationSchema(BaseModel):
    phrase: str = ""
    meaning_cn: str = ""
    example: str = ""
    usage_note: str = ""

    @field_validator("phrase", "meaning_cn", "example", "usage_note", mode="before")
    @classmethod
    def _coerce_str(cls, v: Any) -> str:
        return "" if v is None else str(v).strip()


class ExampleSchema(BaseModel):
    sentence: str = ""
    translation_cn: str = ""
    ielts_context: str = ""

    @field_validator("sentence", "translation_cn", "ielts_context", mode="before")
    @classmethod
    def _coerce_str(cls, v: Any) -> str:
        return "" if v is None else str(v).strip()


class ItemSchema(BaseModel):
    text: str
    entry_type: str = "word"
    phonetic: str = ""
    part_of_speech: str = ""
    meaning_cn: str = ""
    meaning_en: str = ""
    difficulty: str = "intermediate"
    ielts_module: list[str] = Field(default_factory=lambda: ["all"])
    topics: list[str] = Field(default_factory=list)
    is_highlighted: bool = False
    confidence: float = 1.0
    synonyms: list[SynonymSchema] = Field(default_factory=list)
    collocations: list[CollocationSchema] = Field(default_factory=list)
    examples: list[ExampleSchema] = Field(default_factory=list)
    memory_tip: str = ""

    @field_validator("text", "phonetic", "part_of_speech", "meaning_cn", "meaning_en",
                     "memory_tip", mode="before")
    @classmethod
    def _coerce_str(cls, v: Any) -> str:
        return "" if v is None else str(v).strip()

    @field_validator("entry_type", mode="before")
    @classmethod
    def _valid_entry_type(cls, v: Any) -> str:
        v = (str(v) if v is not None else "word").strip().lower()
        return v if v in VALID_ENTRY_TYPES else "word"

    @field_validator("difficulty", mode="before")
    @classmethod
    def _valid_difficulty(cls, v: Any) -> str:
        v = (str(v) if v is not None else "intermediate").strip().lower()
        return v if v in VALID_DIFFICULTY else "intermediate"

    @field_validator("ielts_module", mode="before")
    @classmethod
    def _valid_modules(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            v = [v]
        if not isinstance(v, (list, tuple)):
            return ["all"]
        cleaned = [str(m).strip().lower() for m in v if str(m).strip()]
        cleaned = [m for m in cleaned if m in VALID_MODULES]
        return cleaned or ["all"]

    @field_validator("topics", mode="before")
    @classmethod
    def _coerce_topics(cls, v: Any) -> list[str]:
        if isinstance(v, str):
            v = [t for t in v.replace(";", ",").split(",")]
        if not isinstance(v, (list, tuple)):
            return []
        return [str(t).strip() for t in v if str(t).strip()]

    @field_validator("confidence", mode="before")
    @classmethod
    def _clamp_confidence(cls, v: Any) -> float:
        try:
            f = float(v)
        except (TypeError, ValueError):
            return 1.0
        return max(0.0, min(1.0, f))


class SourceSentenceSchema(BaseModel):
    sentence: str = ""
    translation_cn: str = ""
    topic: str = ""
    ielts_context: str = ""

    @field_validator("sentence", "translation_cn", "topic", "ielts_context", mode="before")
    @classmethod
    def _coerce_str(cls, v: Any) -> str:
        return "" if v is None else str(v).strip()


class AIResult(BaseModel):
    """The unified result returned by the AI layer for any input type."""

    source_type: str = "manual_entry"
    source_sentence: SourceSentenceSchema | None = None
    items: list[ItemSchema] = Field(default_factory=list)

    @field_validator("source_type", mode="before")
    @classmethod
    def _valid_source_type(cls, v: Any) -> str:
        v = (str(v) if v is not None else "manual_entry").strip()
        return v if v in VALID_SOURCE_TYPES else "manual_entry"

    @classmethod
    def parse_loose(cls, data: dict) -> "AIResult":
        """Parse a raw dict tolerantly, dropping items without text."""
        if not isinstance(data, dict):
            raise ValueError("AI result must be a JSON object")
        items = data.get("items") or []
        if not isinstance(items, list):
            items = []
        clean_items = [it for it in items if isinstance(it, dict) and str(it.get("text", "")).strip()]
        data = {**data, "items": clean_items}
        result = cls.model_validate(data)
        if result.source_sentence and not result.source_sentence.sentence:
            result.source_sentence = None
        return result
