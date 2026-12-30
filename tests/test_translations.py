"""The language files, which translators edit on Weblate; en.json is the source."""

from __future__ import annotations

import json
import re
import string
from pathlib import Path

import pytest

TRANSLATIONS = Path(__file__).parents[1] / "custom_components" / "xiaomi_s400" / "translations"
LANGUAGES = sorted(p.stem for p in TRANSLATIONS.glob("*.json"))


def _flat(tree: dict, prefix: str = "") -> dict[str, str]:
    out: dict[str, str] = {}
    for key, value in tree.items():
        out |= _flat(value, f"{prefix}{key}.") if isinstance(value, dict) else {prefix + key: value}
    return out


def _load(lang: str) -> dict[str, str]:
    return _flat(json.loads((TRANSLATIONS / f"{lang}.json").read_text(encoding="utf-8")))


def _placeholders(value: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(value) if name}


@pytest.mark.parametrize("lang", LANGUAGES)
def test_language(lang: str) -> None:
    """Missing strings are fine (shown in English); wrong placeholders or empty strings are not."""
    english = _load("en")
    for key, value in _load(lang).items():
        assert isinstance(value, str) and value and value == value.strip(), f"{key}: empty or stray spaces"
        assert "<" not in value and not re.search(r"\w+://", value), f"{key}: HTML or web address"
        if key in english:  # Weblate removes strings English no longer has in its next pull request
            assert _placeholders(value) == _placeholders(english[key]), f"{key}: placeholders differ from English"
