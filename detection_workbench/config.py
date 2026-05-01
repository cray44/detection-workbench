import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml


DEFAULT_MODEL = "claude-sonnet-4-6"
DEFAULT_DB_NAME = "workbench.db"


@dataclass
class WorkbenchConfig:
    sigma_to_spl_path: Optional[Path] = None
    detection_notes_path: Optional[Path] = None
    detection_validator_path: Optional[Path] = None
    model: str = DEFAULT_MODEL
    db_path: Path = field(default_factory=lambda: Path(DEFAULT_DB_NAME))

    @property
    def api_key(self) -> Optional[str]:
        return os.environ.get("ANTHROPIC_API_KEY")


def load_config(start: Path = Path(".")) -> WorkbenchConfig:
    """Walk up from start looking for .workbench.yml."""
    search = start if start.is_dir() else start.parent
    for directory in [search, search.parent, search.parent.parent]:
        candidate = directory / ".workbench.yml"
        if candidate.exists():
            return _parse(candidate)
    return WorkbenchConfig()


def _parse(path: Path) -> WorkbenchConfig:
    with open(path) as f:
        raw = yaml.safe_load(f) or {}

    cfg = WorkbenchConfig()
    cfg.model = raw.get("model", DEFAULT_MODEL)

    def _resolve(key: str) -> Optional[Path]:
        val = raw.get(key)
        return (path.parent / val).resolve() if val else None

    cfg.sigma_to_spl_path = _resolve("sigma_to_spl_path")
    cfg.detection_notes_path = _resolve("detection_notes_path")
    cfg.detection_validator_path = _resolve("detection_validator_path")

    db_raw = raw.get("db_path", DEFAULT_DB_NAME)
    cfg.db_path = (path.parent / db_raw).resolve()

    return cfg


def write_default_config(dest: Path) -> None:
    """Write a starter .workbench.yml alongside the project."""
    content = """\
# detection-workbench config
# API key: set ANTHROPIC_API_KEY env var — never put it here

sigma_to_spl_path: ../sigma-to-spl
detection_notes_path: ../detection-notes
detection_validator_path: ../detection-validator

model: claude-sonnet-4-6
db_path: workbench.db
"""
    dest.write_text(content)
