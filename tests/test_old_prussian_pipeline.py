"""End-to-end verification tests for Old Prussian NLP Legacy (prg / prus1238)."""

from __future__ import annotations

import json
import sqlite3
import unicodedata
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from src.connectors.base import LicenseGate
from src.connectors.berneker_1896_catechisms import Berneker1896CatechismConnector
from src.connectors.berneker_1896_elbing import Berneker1896ElbingConnector
from src.connectors.trautmann_1910_worterbuch import Trautmann1910WorterbuchConnector
from src.database.build_db import build_database, deduplicate_units
from src.database.schema import OldPrussianUnit
from src.dataset.build_cldf import build_cldf
from src.dataset.build_parquet import build_parquet
from src.evaluation.splits_and_stats import build_splits_and_stats
from src.evaluation.tokenization_probe import apply_bpe, train_bpe
from src.normalize.morphology import parse_morph_seg, segment_old_prussian_word, verify_surface_alignment
from src.normalize.orthography import OldPrussianOrthographyNormalizer

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_license_gate_blocks_maziulis_and_allows_public_domain() -> None:
    gate = LicenseGate()
    assert gate.is_redistributable("berneker_1896_elbing") is True
    assert gate.is_redistributable("berneker_1896_catechism1") is True
    assert gate.is_redistributable("berneker_1896_catechism2") is True
    assert gate.is_redistributable("berneker_1896_enchiridion") is True
    assert gate.is_redistributable("trautmann_1910_worterbuch") is True
    assert gate.is_redistributable("maziulis_1988_pezd") is False

    with pytest.raises(KeyError):
        gate.get("unregistered_prg_source")


def test_orthography_normalizer_preserves_original_and_nfc() -> None:
    norm = OldPrussianOrthographyNormalizer()
    r1 = norm.normalize("Lauxnos v,", orthography_system="elbing_1400_latin")
    assert r1.text_original == "Lauxnos v,"
    assert r1.text_norm == "lauxnos"
    assert unicodedata.is_normalized("NFC", r1.text_norm)

    r2 = norm.normalize("Deiwis.", orthography_system="trautmann_1910_latin")
    assert r2.text_norm == "deiwis"


def test_baltic_morphology_segmenter_alignment_and_boundaries() -> None:
    seg1, gl1 = segment_old_prussian_word("deiwiskas")
    assert seg1 == "deiw-isk-as" and gl1 == "full_gold"
    p1 = parse_morph_seg(seg1, gl1)
    assert p1.n_morphemes == 3 and verify_surface_alignment("deiwiskas", seg1)

    seg2, gl2 = segment_old_prussian_word("dangus")
    assert seg2 == "dang-us" and verify_surface_alignment("dangus", seg2)

    seg3, gl3 = segment_old_prussian_word("gallintwei")
    assert seg3 == "gallin-twei" and verify_surface_alignment("gallintwei", seg3)


def test_connectors_load_elbing_catechisms_and_trautmann() -> None:
    elbing = Berneker1896ElbingConnector().load_units()
    ench = Berneker1896CatechismConnector("berneker_1896_enchiridion").load_units()
    trau = Trautmann1910WorterbuchConnector().load_units()

    assert len(elbing) >= 750
    assert len(ench) >= 400
    assert len(trau) >= 900
    assert all(u.dialect == "pomesanian" for u in elbing)
    assert all(u.dialect == "samland" for u in ench)


def test_deduplication_in_doc_only() -> None:
    u1 = OldPrussianUnit(
        id="PRG-T-1",
        source_id="berneker_1896_elbing",
        doc_id="doc_a",
        line_num=1,
        dialect="pomesanian",
        period="1300-1400",
        text_original="Dangus",
        text_translit="Dangus",
        text_norm="dangus",
        morph_seg="dang-us",
        gloss="Hemel",
    )
    u2 = u1.model_copy(update={"id": "PRG-T-2", "line_num": 2})
    u3 = u1.model_copy(update={"id": "PRG-T-3", "doc_id": "doc_b"})
    kept, report = deduplicate_units([u1, u2, u3])
    assert len(kept) == 2 and report["duplicates_removed"] == 1


def test_full_pipeline_zero_leakage_and_exports(tmp_path: Path) -> None:
    db_dir = tmp_path / "db"
    summary = build_database(out_dir=db_dir)
    assert summary["redistributable_units"] > 2000
    assert summary["license_blocked_units_by_source"] == {}

    csv_path = db_dir / "old_prussian_units.csv"
    sqlite_path = db_dir / "old_prussian_corpus.sqlite"
    conn = sqlite3.connect(sqlite_path)
    try:
        n_sql = conn.execute("SELECT COUNT(*) FROM units").fetchone()[0]
    finally:
        conn.close()
    assert n_sql == summary["deduplication"]["kept_units"]

    stats_path = tmp_path / "stats.json"
    splits_path = tmp_path / "splits.json"
    stats, splits = build_splits_and_stats(csv_path=csv_path, stats_out=stats_path, splits_out=splits_path)
    assert stats["morph_audit"]["mismatches"] == 0
    for d_name, d_payload in splits["dialects"].items():
        assert set(d_payload["train_doc_ids"]).isdisjoint(set(d_payload["test_doc_ids"])), f"Leak in {d_name}"

    cldf_dir = tmp_path / "cldf"
    cldf_res = build_cldf(csv_path=csv_path, out_dir=cldf_dir)
    assert cldf_res["exported_examples"] == n_sql

    hf_dir = tmp_path / "hf_repo"
    pq_res = build_parquet(csv_path=csv_path, splits_path=splits_path, out_dir=hf_dir)
    assert pq_res["text_train"] + pq_res["text_test"] == n_sql
    assert len(pq.read_table(hf_dir / "data" / "text" / "train.parquet")) == pq_res["text_train"]


def test_bpe_roundtrip() -> None:
    merges = train_bpe(["deiwis", "deiwiskas", "deiwiskan", "dangus", "dangon"], target_vocab_size=32)
    assert len(merges) > 0
    assert "".join(apply_bpe("deiwiskas", merges)) == "deiwiskas"


def test_production_artifacts_exist() -> None:
    assert (REPO_ROOT / "data" / "database" / "old_prussian_units.csv").exists()
    assert (REPO_ROOT / "data" / "processed" / "cldf" / "examples.csv").exists()
    assert (REPO_ROOT / "data" / "processed" / "hf_repo" / "data" / "text" / "train.parquet").exists()
    probe = REPO_ROOT / "data" / "processed" / "tokenization_probe.json"
    if probe.exists():
        data = json.loads(probe.read_text(encoding="utf-8"))
        assert data["audit"]["locked_unique_words"] > 1000
    strat = REPO_ROOT / "data" / "processed" / "stratified_probe_v01.json"
    if strat.exists():
        sdata = json.loads(strat.read_text(encoding="utf-8"))
        assert "berneker_1896_elbing" in sdata["sources"]
