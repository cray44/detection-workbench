from pathlib import Path
from typing import Optional

import yaml

_DATA_FILE = Path(__file__).parent / "data" / "techniques.yml"


def _load() -> dict:
    with open(_DATA_FILE, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_technique(technique_id: str) -> Optional[dict]:
    data = _load()
    return data.get(technique_id.upper()) or data.get(technique_id)


def list_techniques() -> list[tuple[str, str, list[str]]]:
    """Return list of (id, name, tactics) for all known techniques."""
    data = _load()
    return [
        (tid, entry.get("name", ""), entry.get("tactics", []))
        for tid, entry in data.items()
    ]


def format_technique(technique_id: str, entry: dict) -> str:
    lines = []
    lines.append(f"{technique_id}  {entry.get('name', '')}")
    lines.append(f"  tactics:      {', '.join(entry.get('tactics', []))}")

    ds = entry.get("data_sources", [])
    if ds:
        lines.append(f"  data sources: {ds[0]}")
        for d in ds[1:]:
            lines.append(f"                {d}")

    log_sources = entry.get("log_sources", {})
    if log_sources:
        lines.append("")
        lines.append("  log sources:")
        for source, detail in log_sources.items():
            lines.append(f"    {source}")
            fields = detail.get("fields", [])
            if fields:
                lines.append(f"      fields: {', '.join(fields)}")
            notes = detail.get("notes", "")
            if notes:
                lines.append(f"      notes:  {notes}")

    gaps = entry.get("coverage_gaps", [])
    if gaps:
        lines.append("")
        lines.append("  coverage gaps:")
        for g in gaps:
            lines.append(f"    - {g}")

    notes = entry.get("notes", "")
    if notes:
        lines.append("")
        lines.append(f"  notes: {notes}")

    return "\n".join(lines)
