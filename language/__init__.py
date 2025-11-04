"""Utility helpers for application localisation."""

from __future__ import annotations

import importlib
import os
from functools import lru_cache
from typing import Dict, Iterable

DEFAULT_LANGUAGE = "FR-fr"
_current_language = DEFAULT_LANGUAGE
_translations: Dict[str, str] = {}


def _normalise(code: str) -> str:
    return code.replace("_", "-").strip()


@lru_cache(maxsize=None)
def _load_translations(code: str) -> Dict[str, str]:
    module_name = code.replace("-", "_")
    candidates = [module_name, module_name.lower(), module_name.upper()]
    for cand in candidates:
        try:
            module = importlib.import_module(f"language.{cand}")
            break
        except ModuleNotFoundError:
            module = None
    if module is None:
        raise ModuleNotFoundError(f"No translations for {code}")
    return getattr(module, "TRANSLATIONS", {})


def available_languages() -> Iterable[str]:
    """Return the list of language codes shipped with the application."""

    languages: set[str] = set()
    package_dir = os.path.dirname(__file__)
    for entry in os.listdir(package_dir):
        if not entry.endswith(".py") or entry.startswith("__"):
            continue
        languages.add(_normalise(entry[:-3]))
    return sorted(languages)


def set_language(code: str | None) -> str:
    """Set the active language. Returns the effective language code."""

    global _current_language, _translations

    if not code:
        code = DEFAULT_LANGUAGE
    normalised = _normalise(code)
    try:
        translations = _load_translations(normalised)
    except ModuleNotFoundError:
        if normalised != DEFAULT_LANGUAGE:
            translations = _load_translations(DEFAULT_LANGUAGE)
            normalised = DEFAULT_LANGUAGE
        else:
            raise

    _translations = translations
    _current_language = normalised
    return _current_language


def get_language() -> str:
    return _current_language


def tr(text: str, **kwargs) -> str:
    translation = _translations.get(text, text)
    if kwargs:
        try:
            return translation.format(**kwargs)
        except Exception:
            return translation
    return translation


# Initialises the default locale immediately so that module level calls work.
set_language(DEFAULT_LANGUAGE)

