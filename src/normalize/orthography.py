"""Versioned deterministic Unicode NFC orthography normalizer for Old Prussian (prg / prus1238)."""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RULES_PATH = REPO_ROOT / "config" / "orthography_rules.v1.json"

_WS_RE = re.compile(r"\s+")


@dataclass(frozen=True)
class NormalizationResult:
    text_original: str
    text_translit: str
    text_norm: str
    orthography_system: str
    rules_version: str
    applied_rule_ids: tuple[str, ...]


class OldPrussianOrthographyNormalizer:
    """Multi-source versioned NFC orthography normalizer for Old Prussian."""

    def __init__(self, rules_path: Path = DEFAULT_RULES_PATH) -> None:
        self.rules_path = rules_path
        data: dict[str, Any] = json.loads(rules_path.read_text(encoding="utf-8"))
        self.version: str = data["version"]
        self._pre = [(r["id"], re.compile(r["pattern"]), r["replacement"]) for r in data["global_pre_rules"]]
        self._sources: dict[str, list[tuple[str, re.Pattern[str], str]]] = {
            src: [(r["id"], re.compile(r["pattern"]), r["replacement"]) for r in rules]
            for src, rules in data["source_rules"].items()
        }
        self._post = [(r["id"], re.compile(r["pattern"]), r["replacement"]) for r in data["global_post_rules"]]

    def normalize(
        self,
        text_original: str,
        orthography_system: str = "elbing_1400_latin",
    ) -> NormalizationResult:
        if orthography_system not in self._sources:
            raise ValueError(
                f"Unknown orthography_system '{orthography_system}'. "
                f"Expected one of {sorted(self._sources)}"
            )

        orig_preserved = text_original.strip()
        translit = _WS_RE.sub(" ", unicodedata.normalize("NFC", orig_preserved)).strip()
        translit = translit.replace("\u2018", "'").replace("\u2019", "'").replace("\u017f", "s")

        text = unicodedata.normalize("NFC", orig_preserved).strip().lower()
        applied: list[str] = []

        for rule_id, pattern, repl in self._pre:
            new_text = pattern.sub(repl, text)
            if new_text != text:
                applied.append(rule_id)
                text = new_text

        for rule_id, pattern, repl in self._sources[orthography_system]:
            new_text = pattern.sub(repl, text)
            if new_text != text:
                applied.append(rule_id)
                text = new_text

        for rule_id, pattern, repl in self._post:
            new_text = pattern.sub(repl, text)
            if new_text != text:
                applied.append(rule_id)
                text = new_text

        text_norm = unicodedata.normalize("NFC", text.strip())
        return NormalizationResult(
            text_original=orig_preserved,
            text_translit=translit,
            text_norm=text_norm,
            orthography_system=orthography_system,
            rules_version=self.version,
            applied_rule_ids=tuple(applied),
        )
