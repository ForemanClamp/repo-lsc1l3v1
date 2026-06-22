"""Shared constant values used across the UI and services."""

from __future__ import annotations

BUILTIN_TOPICS = [
    "Education",
    "Technology",
    "Environment",
    "Government",
    "Society",
    "Health",
    "Culture",
    "Work",
    "Crime",
    "Media",
    "Globalization",
    "Attitude",
    "Personal Growth",
    "Finance",
    "Law",
    "Deception",
]

DIFFICULTIES = ["basic", "intermediate", "advanced", "high_score"]
DIFFICULTY_LABELS = {
    "basic": "基础",
    "intermediate": "进阶",
    "advanced": "高级",
    "high_score": "高分",
}

ENTRY_TYPES = ["word", "phrase", "sentence"]
ENTRY_TYPE_LABELS = {"word": "单词", "phrase": "短语", "sentence": "句子"}

SOURCE_TYPES = ["manual", "text", "image", "article", "demo"]
SOURCE_TYPE_LABELS = {
    "manual": "手动",
    "text": "文本",
    "image": "图片",
    "article": "文章",
    "demo": "示例",
}

IELTS_MODULES = ["all", "writing", "speaking", "reading", "listening"]
