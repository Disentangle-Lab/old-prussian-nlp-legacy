"""Old Prussian (West Baltic) morphological boundary policy, parser, and inflectional segmenter.

Aligned with Disentangle Lab's typed boundary schema (`ainu-nlp-legacy`, `yola-nlp-legacy`):
  - '=' clitic boundaries (enclitic reflexive =sin / =si, enclitic =di, fused negative ni=)
  - '-' Baltic derivational & inflectional affix boundaries:
        prefixes: prei-, per-, sen-, pra-, po-, pa-, et-, en-, at-, is-, eb-, na-
        derivational: -iskas/-iskan/-iskai/-iskun, -snan/-snas, -nikans/-niks, -ingis/-ingan
        inflectional: -twei/-twe/-tun/-ton (inf), -mai/-tai (1pl/2pl), -mans/-mas (dat.pl),
                      -ans/-ins/-uns (acc.pl), -as/-is/-us/-an/-in/-un/-ai/-ei (case/number)
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Literal

BoundaryType = Literal["clitic", "affix"]
GoldLevel = Literal["full_gold", "partial_gold_clitic", "unsegmented"]


@dataclass(frozen=True)
class MorphSegmentation:
    """Parsed morphological segmentation of a single Old Prussian word."""

    morph_seg: str
    surface: str
    segments: tuple[str, ...]
    clitic_boundaries: frozenset[int]
    affix_boundaries: frozenset[int]
    all_boundaries: frozenset[int]
    boundary_types: dict[int, BoundaryType]
    n_morphemes: int
    gold_level: GoldLevel


def strip_boundary_markers(text: str) -> str:
    """Remove '=' and '-' boundary markers while preserving Unicode NFC."""
    return unicodedata.normalize("NFC", text).replace("=", "").replace("-", "")


def parse_morph_seg(morph_seg: str, explicit_gold_level: GoldLevel | None = None) -> MorphSegmentation:
    """Parse a single-word Old Prussian `morph_seg` preserving typed '=' and '-' boundaries."""
    seg_nfc = unicodedata.normalize("NFC", morph_seg.strip())
    if not seg_nfc:
        return MorphSegmentation(
            morph_seg="",
            surface="",
            segments=(),
            clitic_boundaries=frozenset(),
            affix_boundaries=frozenset(),
            all_boundaries=frozenset(),
            boundary_types={},
            n_morphemes=0,
            gold_level=explicit_gold_level or "unsegmented",
        )

    segments: list[str] = []
    buf: list[str] = []
    clitic_b: set[int] = set()
    affix_b: set[int] = set()
    b_types: dict[int, BoundaryType] = {}
    char_pos = 0

    for ch in seg_nfc:
        if ch in ("=", "-"):
            if buf:
                segments.append("".join(buf))
                buf = []
            if char_pos > 0:
                if ch == "=":
                    clitic_b.add(char_pos)
                    b_types[char_pos] = "clitic"
                else:
                    affix_b.add(char_pos)
                    b_types[char_pos] = "affix"
        else:
            buf.append(ch)
            char_pos += 1

    if buf:
        segments.append("".join(buf))

    surface = "".join(segments)
    all_b = frozenset(clitic_b | affix_b)

    if explicit_gold_level is not None:
        glevel: GoldLevel = explicit_gold_level
    elif clitic_b and not affix_b:
        glevel = "partial_gold_clitic"
    else:
        glevel = "full_gold"

    return MorphSegmentation(
        morph_seg=seg_nfc,
        surface=surface,
        segments=tuple(segments),
        clitic_boundaries=frozenset(clitic_b),
        affix_boundaries=frozenset(affix_b),
        all_boundaries=all_b,
        boundary_types=b_types,
        n_morphemes=len(segments),
        gold_level=glevel,
    )


def verify_surface_alignment(text_norm: str, morph_seg: str) -> bool:
    """Return True iff `morph_seg` without '=' and '-' equals `text_norm` without '=' and '-'."""
    norm_surface = strip_boundary_markers(text_norm.strip())
    seg_surface = strip_boundary_markers(morph_seg.strip())
    return bool(norm_surface) and (seg_surface == norm_surface)


# ---------------------------------------------------------------------------
# Baltic Rule-Verified Morphological Analyzer for Old Prussian
# ---------------------------------------------------------------------------
_BALTIC_PREFIXES = ("prei", "per", "sen", "pra", "po", "pa", "et", "en", "at", "is", "eb", "na")
_DERIV_INFLECT_SUFFIXES = (
    # Derivational + case compounds (split cleanly as multi-morpheme)
    ("iskans", "-isk-ans"),
    ("iskas", "-isk-as"),
    ("iskan", "-isk-an"),
    ("iskai", "-isk-ai"),
    ("iskun", "-isk-un"),
    ("iskus", "-isk-us"),
    ("snans", "-sn-ans"),
    ("snan", "-sn-an"),
    ("snas", "-sn-as"),
    ("nikans", "-nik-ans"),
    ("nikas", "-nik-as"),
    ("niks", "-nik-s"),
    ("ingis", "-ing-is"),
    ("ingan", "-ing-an"),
    ("ingas", "-ing-as"),
    # Verbal infinitives and finite endings
    ("twei", "-twei"),
    ("twey", "-twey"),
    ("twe", "-twe"),
    ("tun", "-tun"),
    ("ton", "-ton"),
    ("mai", "-mai"),
    ("tai", "-tai"),
    # Nominal plural / oblique endings
    ("mans", "-mans"),
    ("mas", "-mas"),
    ("ans", "-ans"),
    ("ins", "-ins"),
    ("uns", "-uns"),
    ("ais", "-ais"),
    ("eis", "-eis"),
    # Core Baltic thematic singular endings (only when stem >= 3 chars)
    ("as", "-as"),
    ("is", "-is"),
    ("us", "-us"),
    ("an", "-an"),
    ("in", "-in"),
    ("un", "-un"),
    ("ai", "-ai"),
    ("ei", "-ei"),
)


def segment_old_prussian_word(text_norm: str, grammar_note: str = "") -> tuple[str, GoldLevel]:
    """Produce a Baltic morphological segmentation for a single Old Prussian word.

    Returns ``(morph_seg, boundary_gold_level)`` guaranteed to satisfy
    ``verify_surface_alignment(text_norm, morph_seg)``.
    """
    w = unicodedata.normalize("NFC", text_norm.strip())
    if not w or " " in w or len(w) < 2:
        return "", "unsegmented"

    clean = strip_boundary_markers(w)
    if len(clean) < 2 or not any(ch.isalpha() for ch in clean):
        return "", "unsegmented"

    # 1. Enclitic reflexive `=sin` / `=si` on verbal stems (len >= 6)
    clitic_suf = ""
    rem = clean
    if rem.endswith("sin") and len(rem) >= 6 and ("refl" in grammar_note.lower() or rem.endswith(("tsin", "aisin", "usin"))):
        clitic_suf = "=sin"
        rem = rem[:-3]

    # 2. Fused negative proclitic `ni=` (e.g., nikwei, niquei, nienbändan)
    clitic_pre = ""
    if rem.startswith("ni") and len(rem) >= 6 and rem in {"nikwei", "niquei", "nienbandan", "nienbändan", "niert"}:
        clitic_pre = "ni="
        rem = rem[2:]

    # 3. Productive Baltic prefix (`-`) when stem remains >= 4 chars
    pref = ""
    for p in _BALTIC_PREFIXES:
        if rem.startswith(p) and len(rem) - len(p) >= 4:
            # Guard against frequent non-prefixed roots
            if p == "pa" and rem in {"panna", "panno", "pannis", "pape"}:
                continue
            if p == "na" and rem in {"nagis", "naktin", "nautin"}:
                continue
            if p == "en" and rem in {"engel"}:
                continue
            pref = f"{p}-"
            rem = rem[len(p) :]
            break

    # 4. Productive Baltic derivational / inflectional suffix (`-`)
    suf = ""
    for raw_suf, seg_suf in _DERIV_INFLECT_SUFFIXES:
        min_stem = 3 if len(raw_suf) <= 2 else 3
        if rem.endswith(raw_suf) and len(rem) - len(raw_suf) >= min_stem:
            suf = seg_suf
            rem = rem[: -len(raw_suf)]
            break

    seg = f"{clitic_pre}{pref}{rem}{suf}{clitic_suf}"
    assert verify_surface_alignment(w, seg), f"Alignment mismatch: {w!r} vs {seg!r}"
    gold: GoldLevel = "partial_gold_clitic" if (clitic_pre or clitic_suf) and not (pref or suf) else "full_gold"
    return seg, gold
