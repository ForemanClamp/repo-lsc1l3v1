"""Tests for AI JSON extraction and schema validation."""

from __future__ import annotations

import pytest

from app.schemas import AIResult
from app.utils.json_utils import extract_json


def test_extract_plain_json():
    data = extract_json('{"a": 1, "items": []}')
    assert data["a"] == 1


def test_extract_fenced_json():
    raw = "Here is the result:\n```json\n{\"items\": [{\"text\": \"x\"}]}\n```\nthanks"
    data = extract_json(raw)
    assert data["items"][0]["text"] == "x"


def test_extract_embedded_json():
    raw = 'Sure! {"source_type": "manual_entry", "items": []} done.'
    data = extract_json(raw)
    assert data["source_type"] == "manual_entry"


def test_extract_invalid_raises():
    with pytest.raises(ValueError):
        extract_json("no json here at all")


def test_ai_result_parses_full_payload():
    payload = {
        "source_type": "sentence_breakdown_text",
        "source_sentence": {
            "sentence": "Optimism equips us with courage.",
            "translation_cn": "乐观赋予我们勇气。",
            "topic": "attitude",
            "ielts_context": "Writing Task 2",
        },
        "items": [
            {
                "text": "optimism",
                "entry_type": "word",
                "phonetic": "/ˈɒptɪmɪzəm/",
                "part_of_speech": "noun",
                "meaning_cn": "乐观",
                "difficulty": "intermediate",
                "ielts_module": ["writing", "speaking"],
                "topics": ["attitude"],
                "confidence": 0.95,
                "synonyms": [{"word": "hopefulness"}],
                "collocations": [{"phrase": "optimism about sth"}],
                "examples": [{"sentence": "There is optimism about the future."}],
            }
        ],
    }
    result = AIResult.parse_loose(payload)
    assert result.source_type == "sentence_breakdown_text"
    assert result.source_sentence.sentence.startswith("Optimism")
    assert len(result.items) == 1
    item = result.items[0]
    assert item.text == "optimism"
    assert item.ielts_module == ["writing", "speaking"]
    assert item.confidence == 0.95


def test_ai_result_tolerates_bad_values():
    payload = {
        "source_type": "weird_unknown_type",
        "items": [
            {"text": "valid", "difficulty": "nonsense", "entry_type": "???",
             "ielts_module": "writing", "confidence": "high", "topics": "a, b"},
            {"text": "   ", "meaning_cn": "should be dropped"},  # empty text -> dropped
            {"meaning_cn": "no text key"},  # dropped
        ],
    }
    result = AIResult.parse_loose(payload)
    # unknown source_type falls back; only the one valid item is kept.
    assert result.source_type == "manual_entry"
    assert len(result.items) == 1
    item = result.items[0]
    assert item.difficulty == "intermediate"  # invalid normalised
    assert item.entry_type == "word"
    assert item.ielts_module == ["writing"]
    assert item.confidence == 1.0  # invalid float -> default
    assert item.topics == ["a", "b"]


def test_ai_result_requires_object():
    with pytest.raises(ValueError):
        AIResult.parse_loose([1, 2, 3])
