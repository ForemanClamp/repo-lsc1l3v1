"""Export the vocabulary library to CSV, JSON, and Anki-importable CSV."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from . import crud
from .config import ensure_directories, load_settings
from .models import Entry


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _export_path(filename: str) -> Path:
    settings = ensure_directories(load_settings())
    return settings.export_dir / filename


def _entry_to_dict(entry: Entry) -> dict:
    return {
        "id": entry.id,
        "text": entry.text,
        "entry_type": entry.entry_type,
        "phonetic": entry.phonetic,
        "part_of_speech": entry.part_of_speech,
        "meaning_cn": entry.meaning_cn,
        "meaning_en": entry.meaning_en,
        "difficulty": entry.difficulty,
        "ielts_module": entry.ielts_module,
        "topic": entry.topic,
        "source_type": entry.source_type,
        "memory_tip": entry.memory_tip,
        "is_highlighted": entry.is_highlighted,
        "confidence": entry.confidence,
        "synonyms": [
            {"word": s.synonym, "difference_note": s.difference_note, "example": s.example}
            for s in entry.synonyms
        ],
        "collocations": [
            {"phrase": c.phrase, "meaning_cn": c.meaning_cn, "example": c.example,
             "usage_note": c.usage_note}
            for c in entry.collocations
        ],
        "examples": [
            {"sentence": e.sentence, "translation_cn": e.translation_cn,
             "ielts_context": e.ielts_context}
            for e in entry.examples
        ],
    }


def _join_synonyms(entry: Entry) -> str:
    return "; ".join(s.synonym for s in entry.synonyms if s.synonym)


def _join_collocations(entry: Entry) -> str:
    return "; ".join(c.phrase for c in entry.collocations if c.phrase)


def _first_example(entry: Entry) -> str:
    return entry.examples[0].sentence if entry.examples else ""


def export_csv(session: Session, filename: str | None = None) -> Path:
    entries = crud.list_entries(session)
    path = _export_path(filename or f"ielts_vocab_{_timestamp()}.csv")
    fields = [
        "text", "entry_type", "phonetic", "part_of_speech", "meaning_cn", "meaning_en",
        "difficulty", "ielts_module", "topic", "source_type", "synonyms", "collocations",
        "examples", "memory_tip",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for e in entries:
            writer.writerow({
                "text": e.text,
                "entry_type": e.entry_type,
                "phonetic": e.phonetic,
                "part_of_speech": e.part_of_speech,
                "meaning_cn": e.meaning_cn,
                "meaning_en": e.meaning_en,
                "difficulty": e.difficulty,
                "ielts_module": e.ielts_module,
                "topic": e.topic,
                "source_type": e.source_type,
                "synonyms": _join_synonyms(e),
                "collocations": _join_collocations(e),
                "examples": " | ".join(ex.sentence for ex in e.examples),
                "memory_tip": e.memory_tip,
            })
    return path


def export_json(session: Session, filename: str | None = None) -> Path:
    entries = crud.list_entries(session)
    path = _export_path(filename or f"ielts_vocab_{_timestamp()}.json")
    data = [_entry_to_dict(e) for e in entries]
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def export_anki_csv(session: Session, filename: str | None = None) -> Path:
    """Export an Anki-friendly CSV with columns:
    Front, Back, Example, Synonyms, Collocations, Topic.
    """
    entries = crud.list_entries(session)
    path = _export_path(filename or f"ielts_anki_{_timestamp()}.csv")
    fields = ["Front", "Back", "Example", "Synonyms", "Collocations", "Topic"]
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        for e in entries:
            back_parts = []
            if e.phonetic:
                back_parts.append(e.phonetic)
            if e.part_of_speech:
                back_parts.append(e.part_of_speech)
            if e.meaning_cn:
                back_parts.append(e.meaning_cn)
            if e.meaning_en:
                back_parts.append(e.meaning_en)
            writer.writerow({
                "Front": e.text,
                "Back": " / ".join(back_parts),
                "Example": _first_example(e),
                "Synonyms": _join_synonyms(e),
                "Collocations": _join_collocations(e),
                "Topic": e.topic,
            })
    return path


def export_anki_deck(session: Session, filename: str | None = None) -> Path:
    """Export a real .apkg deck if genanki is available; otherwise fall back to CSV."""
    try:
        import genanki  # type: ignore
    except ImportError:
        return export_anki_csv(session, filename)

    entries = crud.list_entries(session)
    model = genanki.Model(
        1607392319,
        "IELTS Vocab Model",
        fields=[{"name": "Front"}, {"name": "Back"}, {"name": "Example"},
                {"name": "Synonyms"}, {"name": "Collocations"}, {"name": "Topic"}],
        templates=[{
            "name": "Card 1",
            "qfmt": "{{Front}}",
            "afmt": "{{FrontSide}}<hr id=answer>{{Back}}<br><br>{{Example}}"
                    "<br><br><b>Synonyms:</b> {{Synonyms}}"
                    "<br><b>Collocations:</b> {{Collocations}}<br><b>Topic:</b> {{Topic}}",
        }],
    )
    deck = genanki.Deck(2059400110, "IELTS Vocabulary Studio")
    for e in entries:
        deck.add_note(genanki.Note(model=model, fields=[
            e.text,
            " / ".join(p for p in [e.phonetic, e.part_of_speech, e.meaning_cn, e.meaning_en] if p),
            _first_example(e),
            _join_synonyms(e),
            _join_collocations(e),
            e.topic,
        ]))
    path = _export_path(filename or f"ielts_vocab_{_timestamp()}.apkg")
    genanki.Package(deck).write_to_file(str(path))
    return path
