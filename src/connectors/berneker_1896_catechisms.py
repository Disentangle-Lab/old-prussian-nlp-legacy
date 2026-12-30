"""Connector for the Three Old Prussian Catechisms (1545 I, 1545 II, 1561 Enchiridion) via Berneker (1896).

In Berneker (1896, pp. 1-87), facing pages pair German (even pages) with
Old Prussian (odd pages, Samland dialect). This connector extracts Old Prussian
odd-page sentences per monument, joins hyphenated line-wraps, and records the
facing German page context as `translation_de`.
"""

from __future__ import annotations

import re
from pathlib import Path

from src.connectors.base import LicenseGate
from src.database.schema import OldPrussianUnit
from src.normalize.orthography import OldPrussianOrthographyNormalizer

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_PATH = REPO_ROOT / "data" / "raw" / "berneker_1896" / "berneker_1896_djvu.txt"

_PAGE_MARKER_RE = re.compile(r"^[—\-]+\s*(\d{1,3})\s*[—\-]+$")

# Old Prussian distinctive markers vs Early New High German markers to guarantee pure PRG pages
_PRG_CUES = ("bhe", "stas", "stai", "tawa", "nouson", "deiw", "tur", "swint", "kaita", "wirst", "as ", "thou", "twai", "stessei", "prei", "adder", "beggi", "kaden", "giw", "emnen")
_DE_CUES = ("und ", "vnd ", "der ", "die ", "das ", "ich ", "wir ", "nicht ", "gott ", "herr ", "vater ", "solt ", "auch ", "durch ")

_MONUMENT_RANGES = {
    "berneker_1896_catechism1": (4, 11, "1545", "cat1_1545"),
    "berneker_1896_catechism2": (14, 21, "1545", "cat2_1545"),
    "berneker_1896_enchiridion": (24, 87, "1561", "ench_1561"),
}


def _is_old_prussian_page(text: str) -> bool:
    low = " " + text.lower() + " "
    prg_score = sum(low.count(c) for c in _PRG_CUES)
    de_score = sum(low.count(c) for c in _DE_CUES)
    return prg_score >= 2 and prg_score >= de_score


def _join_wrapped_text(raw_lines: list[str]) -> str:
    joined = ""
    for ln in raw_lines:
        s = re.sub(r"\s+", " ", ln).strip()
        if not s or len(s) <= 2:
            continue
        if joined.endswith("-"):
            joined = joined[:-1] + s
        elif joined:
            joined = joined + " " + s
        else:
            joined = s
    return joined


class Berneker1896CatechismConnector:
    """Parse one of the three Old Prussian Catechisms (1545 I, 1545 II, 1561 Enchiridion)."""

    def __init__(
        self,
        source_id: str,
        raw_path: Path = DEFAULT_RAW_PATH,
        normalizer: OldPrussianOrthographyNormalizer | None = None,
    ) -> None:
        if source_id not in _MONUMENT_RANGES:
            raise ValueError(f"Unsupported catechism source_id: {source_id}")
        self.source_id = source_id
        self.raw_path = raw_path
        self.normalizer = normalizer or OldPrussianOrthographyNormalizer()
        self.gate = LicenseGate()
        self.meta = self.gate.get(self.source_id)

    def load_units(self) -> list[OldPrussianUnit]:
        if not self.raw_path.exists():
            return []

        lines = self.raw_path.read_text(encoding="utf-8", errors="replace").splitlines()
        p_start, p_end, period, doc_prefix = _MONUMENT_RANGES[self.source_id]

        # Split lines into page buckets by Berneker page markers "— N —"
        pages: dict[int, list[str]] = {}
        cur_page: int | None = None
        for ln in lines[:4300]:
            m = _PAGE_MARKER_RE.match(ln.strip())
            if m:
                cur_page = int(m.group(1))
                pages.setdefault(cur_page, [])
                continue
            if cur_page is not None and p_start <= cur_page <= p_end:
                pages[cur_page].append(ln)

        units: list[OldPrussianUnit] = []
        seq = 0

        for pnum in sorted(pages):
            page_text = _join_wrapped_text(pages[pnum])
            if not page_text or not _is_old_prussian_page(page_text):
                continue

            # Facing German page is usually pnum - 1
            de_facing = _join_wrapped_text(pages.get(pnum - 1, []))[:300]
            # Split Old Prussian page text into sentences on . ! ?
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", page_text) if len(s.strip()) >= 8]
            doc_id = f"{doc_prefix}_p{pnum:02d}"

            for idx, sent in enumerate(sents, start=1):
                norm_res = self.normalizer.normalize(sent, orthography_system=self.meta.orthography_system)
                if not norm_res.text_norm or len(norm_res.text_norm) < 5:
                    continue
                seq += 1
                units.append(
                    OldPrussianUnit(
                        id=f"PRG-{doc_prefix.upper()}-{seq:04d}",
                        source_id=self.source_id,
                        doc_id=doc_id,
                        line_num=idx,
                        dialect="samland",
                        period=period,
                        script_original="latin",
                        text_original=sent,
                        text_translit=norm_res.text_translit,
                        text_norm=norm_res.text_norm,
                        morph_seg="",
                        gloss=de_facing[:120],
                        gloss_status="attested" if de_facing else "unverified",
                        boundary_gold_level="unsegmented",
                        translation_de=de_facing,
                        grammar_note=f"Berneker (1896) p. {pnum}",
                        unit_type="sentence",
                        confidence="medium",
                        rules_version=norm_res.rules_version,
                    )
                )

        return units
