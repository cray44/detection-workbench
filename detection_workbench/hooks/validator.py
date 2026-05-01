from pathlib import Path
from typing import Optional


def run_validate(
    rule_path: Path,
    test_data_path: Optional[Path],
) -> tuple[str, str]:
    """Run detection-validator against rule_path + test_data_path.

    Returns (status, summary_line) where status is PASS/WARN/SKIP/FAIL/ERROR.
    """
    try:
        from detection_validator.runner import run_rule
        from detection_validator.hooks.converter import _get_converter_default
    except ImportError:
        # Fall back to importing converter directly
        try:
            from sigma_to_spl.converter import Converter
            from sigma_to_spl.config import default_config
            from detection_validator.runner import run_rule

            converter = Converter(default_config())
        except ImportError:
            return "ERROR", "detection-validator or sigma-to-spl not installed"

    try:
        from sigma_to_spl.converter import Converter
        from sigma_to_spl.config import default_config
        from detection_validator.runner import run_rule

        converter = Converter(default_config())
        result = run_rule(rule_path, test_data_path, converter)

        parts = [result.status]
        if result.malicious_total:
            parts.append(f"malicious: {result.malicious_matched}/{result.malicious_total}")
        if result.benign_total:
            parts.append(f"benign: {result.benign_matched}/{result.benign_total}")
        if result.error_message:
            parts.append(result.error_message)

        return result.status, "  ".join(parts)

    except Exception as exc:
        return "ERROR", str(exc)
