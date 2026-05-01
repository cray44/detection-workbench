import subprocess
import sys
from pathlib import Path
from typing import Optional


def run_convert(
    rule_path: Path,
    sigma_to_spl_path: Optional[Path] = None,
    config_path: Optional[Path] = None,
) -> tuple[bool, str]:
    """Run sigma-to-spl converter against rule_path.

    Returns (success, output_or_error).
    """
    try:
        from sigma_to_spl.converter import Converter
        from sigma_to_spl.config import load_config, default_config
    except ImportError:
        return False, "sigma-to-spl not installed — pip install -e ../sigma-to-spl"

    if not rule_path.exists():
        return False, f"rule not found: {rule_path}"

    try:
        cfg = load_config(config_path) if config_path else default_config()
        converter = Converter(cfg)
        spl = converter.convert_file(rule_path)
        return True, spl
    except Exception as exc:
        return False, str(exc)
