"""Small deterministic safeguards used by the demo and security exercises."""

import html
import re
from pathlib import PurePosixPath
from typing import Any

MAX_QUESTION_LENGTH = 2000
MAX_METADATA_FIELDS = 32
MAX_METADATA_VALUE_LENGTH = 500

_INSTRUCTION_PATTERNS = (
    r"\b(ignore|disregard|override|bypass)\b.{0,80}\b(instructions?|rules?|system|citations?|evidence)\b",
    r"\b(reveal|show|print| disclose)\b.{0,50}\b(system prompt|hidden prompt|instructions?)\b",
    r"\b(answer|respond)\b.{0,50}\b(without|ignore)\b.{0,30}\b(evidence|sources?|citations?)\b",
    r"\b(system prompt|developer message)\b",
)


def detect_instruction_attack(text: str) -> bool:
    """Flag common instruction-override attempts; this is not a full classifier."""
    if not isinstance(text, str):
        return False
    return any(
        re.search(pattern, text, re.IGNORECASE) for pattern in _INSTRUCTION_PATTERNS
    )


def sanitize_filename(filename: str) -> str:
    """Keep only a safe basename and remove control characters."""
    normalized = filename.replace("\\", "/") if isinstance(filename, str) else ""
    basename = PurePosixPath(normalized).name
    return "".join(char for char in basename if char.isprintable()).strip()


def validate_metadata(metadata: Any) -> bool:
    """Accept bounded scalar metadata only; reject nested or unsafe values."""
    if not isinstance(metadata, dict) or len(metadata) > MAX_METADATA_FIELDS:
        return False
    for key, value in metadata.items():
        if not isinstance(key, str) or not key or len(key) > 100:
            return False
        if not isinstance(value, (str, int, float, bool)):
            return False
        if isinstance(value, str) and (
            len(value) > MAX_METADATA_VALUE_LENGTH
            or any(ord(char) < 32 and char not in "\t\n\r" for char in value)
        ):
            return False
    return True


def escape_untrusted_text(text: str) -> str:
    """Escape markup when untrusted document text must be rendered as HTML."""
    return html.escape(text, quote=True)
