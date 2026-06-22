"""Robust JSON extraction from possibly-noisy LLM responses."""

from __future__ import annotations

import json
import re
from typing import Any

_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


def _find_balanced(text: str) -> str | None:
    """Find the first balanced {...} or [...] block in text."""
    start = None
    opener = None
    for i, ch in enumerate(text):
        if ch in "{[":
            start = i
            opener = ch
            break
    if start is None:
        return None
    closer = "}" if opener == "{" else "]"
    depth = 0
    in_str = False
    escape = False
    for i in range(start, len(text)):
        ch = text[i]
        if in_str:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == opener:
            depth += 1
        elif ch == closer:
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    return None


def extract_json(raw: str) -> Any:
    """Extract and parse a JSON object/array from an arbitrary string.

    Handles: clean JSON, markdown-fenced JSON, and JSON embedded in prose.
    Raises ``ValueError`` if nothing parseable is found.
    """
    if raw is None:
        raise ValueError("Empty AI response")
    text = raw.strip()
    if not text:
        raise ValueError("Empty AI response")

    # 1. Direct parse.
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # 2. Fenced code block.
    m = _FENCE_RE.search(text)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            text = m.group(1)

    # 3. First balanced block.
    block = _find_balanced(text)
    if block is not None:
        return json.loads(block)

    raise ValueError("No valid JSON found in AI response")


def dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)
