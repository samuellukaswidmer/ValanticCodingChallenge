from __future__ import annotations

from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from src.core.models import JobTransferRecord
from src.domains import workflow


DEFAULT_XLSX_PATH = Path(
    "/Users/PraunHSG/Downloads/Cases/Case 2 Stark - URL-to-Data The Validation Challenge/Produktübersicht mit ERP-Attributen.xlsx"
)
DEFAULT_SHEET_NAME = "Produkte Validierung"
NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def run_manual_validation_benchmark(
    path: Path = DEFAULT_XLSX_PATH,
    sheet_name: str = DEFAULT_SHEET_NAME,
) -> dict[str, Any]:
    rows = load_sheet_rows(path, sheet_name)
    scores: list[float] = []
    per_case_results: list[dict[str, Any]] = []

    for index, row in enumerate(rows, start=1):
        actual = row_to_transfer_record(row, index)
        if not actual.url:
            continue

        try:
            result = workflow.run(actual.url)
            final_output = result.final_validation_output.final_output
        except Exception as exc:
            scores.append(0.0)
            per_case_results.append(
                {
                    "id": actual.ID,
                    "error": str(exc),
                    "best_score": 0.0,
                    "actual": actual.model_dump(),
                }
            )
            continue

        score = score_seed_against_actual(final_output, actual)
        scores.append(score)
        per_case_results.append(
            {
                "id": actual.ID,
                "best_score": round(score, 4),
                "actual": actual.model_dump(),
                "pipeline_output": final_output.model_dump(),
                "manual_validation_derived_count": len(result.manual_validation_output.derived_records),
                "findings": result.manual_validation_output.findings,
            }
        )

    average_score = sum(scores) / len(scores) if scores else 0.0
    return {
        "average_score": round(average_score, 4),
        "case_count": len(scores),
        "min_score": round(min(scores), 4) if scores else 0.0,
        "max_score": round(max(scores), 4) if scores else 0.0,
        "results": per_case_results,
    }


def load_sheet_rows(path: Path, sheet_name: str) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Benchmark workbook not found: {path}")

    with ZipFile(path) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        shared_strings = _load_shared_strings(archive)
        sheet_target = _resolve_sheet_target(workbook, rels, sheet_name)
        sheet = ET.fromstring(archive.read(f"xl/{sheet_target}"))

    parsed_rows: list[dict[str, str]] = []
    rows = sheet.find("a:sheetData", NS)
    if rows is None:
        return parsed_rows

    header_map: dict[str, str] = {}
    for row_index, row in enumerate(rows.findall("a:row", NS), start=1):
        values = _parse_row(row, shared_strings)
        if row_index == 1:
            header_map = values
            continue
        normalized = {header_map.get(col, col): value for col, value in values.items() if col in header_map}
        if any(value for value in normalized.values()):
            parsed_rows.append(normalized)
    return parsed_rows


def _load_shared_strings(archive: ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    values: list[str] = []
    for item in root.findall("a:si", NS):
        values.append("".join(node.text or "" for node in item.iterfind(".//a:t", NS)))
    return values


def _resolve_sheet_target(workbook: ET.Element, rels: ET.Element, sheet_name: str) -> str:
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
    sheets = workbook.find("a:sheets", NS)
    if sheets is None:
        raise ValueError("Workbook contains no sheets.")

    relation_map = {
        rel.attrib["Id"]: rel.attrib["Target"]
        for rel in rels.findall("{http://schemas.openxmlformats.org/package/2006/relationships}Relationship")
    }
    for sheet in sheets:
        if sheet.attrib.get("name") == sheet_name:
            rel_id = sheet.attrib[f"{rel_ns}id"]
            return relation_map[rel_id]
    raise ValueError(f"Sheet '{sheet_name}' not found.")


def _parse_row(row: ET.Element, shared_strings: list[str]) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for cell in row.findall("a:c", NS):
        ref = cell.attrib["r"]
        column = "".join(ch for ch in ref if ch.isalpha())
        cell_type = cell.attrib.get("t")
        value_node = cell.find("a:v", NS)
        if value_node is None:
            parsed[column] = ""
            continue
        if cell_type == "s":
            parsed[column] = shared_strings[int(value_node.text)]
        else:
            parsed[column] = value_node.text or ""
    return parsed


def row_to_transfer_record(row: dict[str, str], index: int) -> JobTransferRecord:
    return JobTransferRecord(
        ID=f"sheet2_row_{index}",
        url=row.get("Produkt-URL (Hersteller)", ""),
        seo_titel=row.get("SEO Titel", ""),
        seo_beschreibung=row.get("SEO Beschreibung", ""),
        lieferant=row.get("Lieferant", ""),
        warengruppe=normalize_category(row.get("Warengruppe", "")),
        mengeneinheit=normalize_unit(row.get("Mengeneinheit", "")),
        masse_lbs_mm=normalize_dimensions(row.get("L / B / S (mm)", "")),
        stueck_pro_gebinde=int(float(row.get("Stück pro Gebinde", "0") or 0)),
        stueck_pro_palette=int(float(row.get("Stück pro Palette", "0") or 0)),
        gewicht_kg=float(row.get("Gewicht in KG", "0") or 0),
        volumen_m3=float(row.get("Volumen in M3", "0") or 0),
        verkaufspreis_chf=float(row.get("Verkaufspreis in Franken", "0") or 0),
    )


def normalize_category(value: str) -> str:
    mapping = {
        "OSB": "holzwerkstoffe",
        "Parkett": "parkett",
        "Kunstharzplatten": "compactplatten",
        "Latten": "latten",
        "Klebstoffe": "klebstoffe",
        "Pflege": "pflegeprodukte",
        "Kanten": "kanten",
    }
    return mapping.get(value.strip(), value.strip().lower())


def normalize_unit(value: str) -> str:
    mapping = {
        "m2": "M2",
        "m1": "LFM",
        "St": "STK",
        "kg": "KG",
    }
    return mapping.get(value.strip(), value.strip().upper())


def normalize_dimensions(value: str) -> str:
    cleaned = value.replace(",", ".").replace("(Eimer)", "").strip()
    parts = [part.strip() for part in cleaned.split("x")]
    if len(parts) != 3:
        return cleaned
    normalized_parts = []
    for part in parts:
        try:
            numeric = float(part)
            normalized_parts.append(str(int(numeric)) if numeric.is_integer() else str(numeric))
        except ValueError:
            normalized_parts.append(part)
    return " x ".join(normalized_parts)


def score_seed_against_actual(candidate: JobTransferRecord, actual: JobTransferRecord) -> float:
    weighted_scores = [
        (field_string_score(candidate.warengruppe, actual.warengruppe), 0.30),
        (field_string_score(candidate.mengeneinheit, actual.mengeneinheit), 0.20),
        (field_float_score(candidate.volumen_m3, actual.volumen_m3, tolerance=0.005), 0.30),
        (field_string_score(candidate.seo_titel, actual.seo_titel), 0.05),
        (field_string_score(candidate.seo_beschreibung, actual.seo_beschreibung), 0.05),
        (field_float_score(candidate.verkaufspreis_chf, actual.verkaufspreis_chf, tolerance=0.5), 0.05),
        (field_string_score(candidate.masse_lbs_mm, actual.masse_lbs_mm), 0.05),
    ]
    return sum(score * weight for score, weight in weighted_scores)


def field_string_score(candidate: str, actual: str) -> float:
    candidate_norm = " ".join(candidate.lower().split())
    actual_norm = " ".join(actual.lower().split())
    if not candidate_norm and not actual_norm:
        return 1.0
    if not candidate_norm or not actual_norm:
        return 0.0
    if candidate_norm == actual_norm:
        return 1.0
    candidate_tokens = set(candidate_norm.split())
    actual_tokens = set(actual_norm.split())
    if not candidate_tokens or not actual_tokens:
        return 0.0
    return len(candidate_tokens & actual_tokens) / len(candidate_tokens | actual_tokens)


def field_float_score(candidate: float, actual: float, tolerance: float) -> float:
    if candidate == 0.0 and actual == 0.0:
        return 1.0
    if actual == 0.0:
        return 0.0 if candidate != 0.0 else 1.0
    delta = abs(candidate - actual)
    if delta <= tolerance:
        return 1.0
    return max(0.0, 1 - (delta / max(abs(actual), tolerance)))
