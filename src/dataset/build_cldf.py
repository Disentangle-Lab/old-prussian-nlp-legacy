"""Export the license-verified Old Prussian corpus to CLDF v1.0."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from src.connectors.base import LicenseGate

REPO_ROOT = Path(__file__).resolve().parents[2]
DB_CSV = REPO_ROOT / "data" / "database" / "old_prussian_units.csv"
CLDF_DIR = REPO_ROOT / "data" / "processed" / "cldf"

_DIALECT_META: dict[str, dict[str, Any]] = {
    "pomesanian": {"Name": "Old Prussian (Pomesanian / Elbing)", "Glottocode": "prus1238", "ISO639P3code": "prg", "Latitude": 54.15, "Longitude": 19.40},
    "samland": {"Name": "Old Prussian (Samland / Königsberg)", "Glottocode": "prus1238", "ISO639P3code": "prg", "Latitude": 54.71, "Longitude": 20.51},
    "unknown": {"Name": "Old Prussian (Unspecified)", "Glottocode": "prus1238", "ISO639P3code": "prg", "Latitude": 54.40, "Longitude": 20.00},
}


def _build_metadata() -> dict[str, Any]:
    return {
        "@context": ["http://www.w3.org/ns/csvw", {"@language": "en"}],
        "dc:conformsTo": "http://cldf.clld.org/v1.0/terms.rdf#Generic",
        "dc:title": "Old Prussian NLP Legacy Multi-Layer CLDF Corpus (prg / prus1238)",
        "dc:license": "https://www.apache.org/licenses/LICENSE-2.0",
        "dc:source": "sources.bib",
        "tables": [
            {
                "url": "languages.csv",
                "dc:conformsTo": "http://cldf.clld.org/v1.0/terms.rdf#LanguageTable",
                "tableSchema": {
                    "columns": [
                        {"name": "ID", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#id", "datatype": "string"},
                        {"name": "Name", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#name", "datatype": "string"},
                        {"name": "Glottocode", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#glottocode", "datatype": "string"},
                        {"name": "ISO639P3code", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#iso639P3code", "datatype": "string"},
                        {"name": "Latitude", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#latitude", "datatype": "decimal"},
                        {"name": "Longitude", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#longitude", "datatype": "decimal"},
                    ],
                    "primaryKey": ["ID"],
                },
            },
            {
                "url": "documents.csv",
                "tableSchema": {
                    "columns": [
                        {"name": "ID", "datatype": "string"},
                        {"name": "Language_ID", "datatype": "string"},
                        {"name": "Source_ID", "datatype": "string"},
                        {"name": "Period", "datatype": "string"},
                        {"name": "Text_License", "datatype": "string"},
                        {"name": "Annotation_License", "datatype": "string"},
                    ],
                    "primaryKey": ["ID"],
                    "foreignKeys": [
                        {"columnReference": ["Language_ID"], "reference": {"resource": "languages.csv", "columnReference": ["ID"]}}
                    ],
                },
            },
            {
                "url": "examples.csv",
                "dc:conformsTo": "http://cldf.clld.org/v1.0/terms.rdf#ExampleTable",
                "tableSchema": {
                    "columns": [
                        {"name": "ID", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#id", "datatype": "string"},
                        {"name": "Language_ID", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#languageReference", "datatype": "string"},
                        {"name": "Document_ID", "datatype": "string"},
                        {"name": "Line_Num", "datatype": "integer"},
                        {"name": "Primary_Text", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#primaryText", "datatype": "string"},
                        {"name": "Transliteration", "datatype": "string"},
                        {"name": "Normalized_Text", "datatype": "string"},
                        {"name": "Analyzed_Word", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#analyzedWord", "datatype": "string"},
                        {"name": "Gloss", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#gloss", "datatype": "string"},
                        {"name": "Translation_DE", "datatype": "string"},
                        {"name": "Grammar_Note", "datatype": "string"},
                        {"name": "Script_Original", "datatype": "string"},
                        {"name": "Boundary_Gold_Level", "datatype": "string"},
                        {"name": "Unit_Type", "datatype": "string"},
                        {"name": "Source", "propertyUrl": "http://cldf.clld.org/v1.0/terms.rdf#source", "datatype": "string"},
                    ],
                    "primaryKey": ["ID"],
                    "foreignKeys": [
                        {"columnReference": ["Language_ID"], "reference": {"resource": "languages.csv", "columnReference": ["ID"]}},
                        {"columnReference": ["Document_ID"], "reference": {"resource": "documents.csv", "columnReference": ["ID"]}},
                    ],
                },
            },
        ],
    }


def build_cldf(csv_path: Path = DB_CSV, out_dir: Path = CLDF_DIR) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    gate = LicenseGate()

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        all_rows = list(csv.DictReader(f))

    rows = [r for r in all_rows if gate.is_redistributable(r["source_id"])]
    blocked_count = len(all_rows) - len(rows)
    dialects_used = sorted({r["dialect"] for r in rows})
    sources_used = sorted({r["source_id"] for r in rows})

    with (out_dir / "languages.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["ID", "Name", "Glottocode", "ISO639P3code", "Latitude", "Longitude"])
        writer.writeheader()
        for d in dialects_used:
            writer.writerow({"ID": d, **_DIALECT_META.get(d, _DIALECT_META["unknown"])})

    docs_seen: dict[str, dict[str, str]] = {}
    for r in rows:
        did = r["doc_id"]
        if did not in docs_seen:
            smeta = gate.get(r["source_id"])
            docs_seen[did] = {
                "ID": did,
                "Language_ID": r["dialect"],
                "Source_ID": r["source_id"],
                "Period": r["period"],
                "Text_License": smeta.text_license,
                "Annotation_License": smeta.annotation_license,
            }
    with (out_dir / "documents.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["ID", "Language_ID", "Source_ID", "Period", "Text_License", "Annotation_License"]
        )
        writer.writeheader()
        for did in sorted(docs_seen):
            writer.writerow(docs_seen[did])

    example_fields = [
        "ID", "Language_ID", "Document_ID", "Line_Num", "Primary_Text", "Transliteration",
        "Normalized_Text", "Analyzed_Word", "Gloss", "Translation_DE", "Grammar_Note",
        "Script_Original", "Boundary_Gold_Level", "Unit_Type", "Source",
    ]
    with (out_dir / "examples.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=example_fields)
        writer.writeheader()
        for r in rows:
            writer.writerow(
                {
                    "ID": r["id"],
                    "Language_ID": r["dialect"],
                    "Document_ID": r["doc_id"],
                    "Line_Num": r["line_num"],
                    "Primary_Text": r["text_original"],
                    "Transliteration": r["text_translit"],
                    "Normalized_Text": r["text_norm"],
                    "Analyzed_Word": r["morph_seg"],
                    "Gloss": r["gloss"],
                    "Translation_DE": r["translation_de"],
                    "Grammar_Note": r["grammar_note"],
                    "Script_Original": r["script_original"],
                    "Boundary_Gold_Level": r["boundary_gold_level"],
                    "Unit_Type": r["unit_type"],
                    "Source": r["source_id"],
                }
            )

    bib_entries: list[str] = []
    for sid in sources_used:
        smeta = gate.get(sid)
        bib_entries.append(
            f"@misc{{{sid},\n"
            f"  title = {{{smeta.title}}},\n"
            f"  note = {{{smeta.citation}}},\n"
            f"  year = {{{smeta.period}}},\n"
            f"  howpublished = {{\\url{{{smeta.provenance_url}}}}}\n"
            f"}}\n"
        )
    (out_dir / "sources.bib").write_text("\n".join(bib_entries), encoding="utf-8")
    (out_dir / "Generic-metadata.json").write_text(
        json.dumps(_build_metadata(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    return {
        "exported_examples": len(rows),
        "blocked_examples": blocked_count,
        "languages": len(dialects_used),
        "documents": len(docs_seen),
        "sources": sources_used,
        "out_dir": str(out_dir),
    }


def main() -> None:
    print(json.dumps(build_cldf(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
