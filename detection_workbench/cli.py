import sys
from pathlib import Path
from typing import Optional

import click

from .config import load_config, write_default_config, WorkbenchConfig
from .db import init_db, get, insert, list_all, update
from .models import Detection, VALID_STATUSES


def _cfg() -> WorkbenchConfig:
    cfg = load_config()
    init_db(cfg.db_path)
    return cfg


def _require(slug: str, cfg: WorkbenchConfig) -> Detection:
    d = get(cfg.db_path, slug)
    if not d:
        click.echo(f"error: no detection with slug '{slug}'", err=True)
        sys.exit(1)
    return d


@click.group()
def cli() -> None:
    """Detection development lifecycle manager."""
    pass


# ---------------------------------------------------------------------------
# workbench init
# ---------------------------------------------------------------------------

@cli.command("init")
def cmd_init() -> None:
    """Write a starter .workbench.yml in the current directory."""
    dest = Path(".workbench.yml")
    if dest.exists():
        click.echo(".workbench.yml already exists")
        return
    write_default_config(dest)
    click.echo(f"wrote {dest} — set ANTHROPIC_API_KEY before running AI commands")


# ---------------------------------------------------------------------------
# workbench new
# ---------------------------------------------------------------------------

@cli.command("new")
@click.argument("technique_id")
@click.option("--slug", "-s", default=None, help="Detection slug (default: derived from technique)")
@click.option("--tactic", "-t", default=None)
@click.option("--hypothesis", "-H", default=None, help="Detection hypothesis (prompted if omitted)")
@click.option("--data-source", "-d", default=None)
@click.option("--threat-context", "-T", default=None)
@click.option("--sigma-rule", default=None, type=click.Path(path_type=Path), help="Path to Sigma rule YAML")
@click.option("--test-data", default=None, type=click.Path(path_type=Path), help="Path to test-data directory")
@click.option("--generate-hypothesis", "-g", is_flag=True, default=False, help="Generate hypothesis via Claude")
def cmd_new(
    technique_id: str,
    slug: Optional[str],
    tactic: Optional[str],
    hypothesis: Optional[str],
    data_source: Optional[str],
    threat_context: Optional[str],
    sigma_rule: Optional[Path],
    test_data: Optional[Path],
    generate_hypothesis: bool,
) -> None:
    """Create a new detection record."""
    cfg = _cfg()

    if not slug:
        slug = technique_id.lower().replace(".", "-")

    if get(cfg.db_path, slug):
        click.echo(f"error: detection '{slug}' already exists", err=True)
        sys.exit(1)

    if hypothesis is None and not generate_hypothesis:
        hypothesis = click.prompt("Hypothesis (what behavior are you detecting?)", default="")
        hypothesis = hypothesis or None

    if generate_hypothesis:
        click.echo(f"generating hypothesis for {technique_id}...")
        from .ai.prompts import build_hypothesis_prompt
        from .ai.client import call
        system, user = build_hypothesis_prompt(technique_id, tactic, threat_context)
        try:
            hypothesis = call(cfg, system, user)
            click.echo("\n--- hypothesis ---")
            click.echo(hypothesis)
            click.echo("--- end ---\n")
        except RuntimeError as e:
            click.echo(f"warning: {e}", err=True)
            hypothesis = None

    d = Detection(
        slug=slug,
        technique_id=technique_id,
        tactic=tactic,
        hypothesis=hypothesis,
        data_source=data_source,
        threat_context=threat_context,
        sigma_rule_path=str(sigma_rule) if sigma_rule else None,
        test_data_path=str(test_data) if test_data else None,
    )
    insert(cfg.db_path, d)
    click.echo(f"created  {slug}  [{d.status}]")


# ---------------------------------------------------------------------------
# workbench status
# ---------------------------------------------------------------------------

@cli.command("status")
@click.option("--filter", "-f", "status_filter", default=None,
              type=click.Choice(VALID_STATUSES), help="Show only this status")
def cmd_status(status_filter: Optional[str]) -> None:
    """Show detection pipeline."""
    cfg = _cfg()
    detections = list_all(cfg.db_path, status=status_filter)

    if not detections:
        click.echo("no detections found")
        return

    by_status: dict[str, list[Detection]] = {}
    for d in detections:
        by_status.setdefault(d.status, []).append(d)

    order = ["idea", "in_progress", "testing", "stable", "deprecated"]
    for status in order:
        group = by_status.get(status, [])
        if not group:
            continue
        click.echo(f"\n{status.upper()} ({len(group)})")
        for d in group:
            val = d.validation_status or ""
            val_tag = f"  [{val}]" if val else ""
            click.echo(f"  {d.slug:<45} {d.technique_id}{val_tag}")

    click.echo()


# ---------------------------------------------------------------------------
# workbench convert
# ---------------------------------------------------------------------------

@cli.command("convert")
@click.argument("slug")
@click.option("--rule", "-r", type=click.Path(path_type=Path), default=None,
              help="Override sigma rule path")
def cmd_convert(slug: str, rule: Optional[Path]) -> None:
    """Run sigma-to-spl converter and store output in the record."""
    cfg = _cfg()
    d = _require(slug, cfg)

    rule_path = rule or (Path(d.sigma_rule_path) if d.sigma_rule_path else None)
    if not rule_path:
        click.echo("error: no sigma rule path on record — pass --rule", err=True)
        sys.exit(1)

    from .hooks.converter import run_convert
    success, output = run_convert(rule_path)

    if success:
        d.last_spl = output
        if d.status == "idea":
            d.status = "in_progress"
        update(cfg.db_path, d)
        click.echo(output)
        click.echo(f"\nstored in record  [{d.status}]")
    else:
        click.echo(f"FAIL  {output}", err=True)
        sys.exit(1)


# ---------------------------------------------------------------------------
# workbench test
# ---------------------------------------------------------------------------

@cli.command("test")
@click.argument("slug")
@click.option("--rule", "-r", type=click.Path(path_type=Path), default=None)
@click.option("--test-data", "-t", type=click.Path(path_type=Path), default=None)
def cmd_test(slug: str, rule: Optional[Path], test_data: Optional[Path]) -> None:
    """Run detection-validator and store result in the record."""
    cfg = _cfg()
    d = _require(slug, cfg)

    rule_path = rule or (Path(d.sigma_rule_path) if d.sigma_rule_path else None)
    td_path = test_data or (Path(d.test_data_path) if d.test_data_path else None)

    if not rule_path:
        click.echo("error: no sigma rule path — pass --rule", err=True)
        sys.exit(1)

    from .hooks.validator import run_validate
    status, summary = run_validate(rule_path, td_path)

    d.validation_status = status
    if status in ("PASS", "WARN") and d.status in ("idea", "in_progress"):
        d.status = "testing"
    update(cfg.db_path, d)

    click.echo(f"{status}  {summary}")
    click.echo(f"stored in record  [{d.status}]")

    if status == "FAIL":
        sys.exit(1)


# ---------------------------------------------------------------------------
# workbench hypothesis
# ---------------------------------------------------------------------------

@cli.command("hypothesis")
@click.argument("slug")
def cmd_hypothesis(slug: str) -> None:
    """Re-generate hypothesis for an existing detection via Claude."""
    cfg = _cfg()
    d = _require(slug, cfg)

    from .ai.prompts import build_hypothesis_prompt
    from .ai.client import call

    if not cfg.api_key:
        click.echo("error: ANTHROPIC_API_KEY not set", err=True)
        sys.exit(1)

    click.echo(f"generating hypothesis for {d.technique_id}...")
    system, user = build_hypothesis_prompt(d.technique_id, d.tactic, d.threat_context)
    output = call(cfg, system, user)

    d.hypothesis = output
    update(cfg.db_path, d)

    click.echo(output)
    click.echo("\nstored in record")


# ---------------------------------------------------------------------------
# workbench critique
# ---------------------------------------------------------------------------

@cli.command("critique")
@click.argument("slug")
@click.option("--rule", "-r", type=click.Path(path_type=Path), default=None)
def cmd_critique(slug: str, rule: Optional[Path]) -> None:
    """Send rule + hypothesis + context to Claude for peer review."""
    cfg = _cfg()
    d = _require(slug, cfg)

    if not cfg.api_key:
        click.echo("error: ANTHROPIC_API_KEY not set", err=True)
        sys.exit(1)

    rule_path = rule or (Path(d.sigma_rule_path) if d.sigma_rule_path else None)
    if not rule_path or not rule_path.exists():
        click.echo("error: sigma rule not found — pass --rule or set sigma_rule_path on record", err=True)
        sys.exit(1)

    if not d.hypothesis:
        click.echo("warning: no hypothesis on record — critique will have less context", err=True)

    sigma_rule = rule_path.read_text(encoding="utf-8")

    test_data_summary = None
    if d.test_data_path:
        td = Path(d.test_data_path)
        counts = []
        for name in ("malicious-sample.json", "benign-sample.json"):
            f = td / name
            if f.exists():
                import json
                data = json.loads(f.read_text(encoding="utf-8"))
                n = len(data) if isinstance(data, list) else 1
                counts.append(f"{name}: {n} event(s)")
        if counts:
            test_data_summary = "\n".join(counts)

    from .ai.prompts import build_critique_prompt
    from .ai.client import call

    system, user = build_critique_prompt(
        slug=d.slug,
        technique_id=d.technique_id,
        tactic=d.tactic,
        hypothesis=d.hypothesis or "(no hypothesis recorded)",
        sigma_rule=sigma_rule,
        threat_context=d.threat_context,
        test_data_summary=test_data_summary,
    )

    click.echo(f"critiquing {slug} via {cfg.model}...")
    output = call(cfg, system, user, max_tokens=3000)

    d.critique_output = output
    update(cfg.db_path, d)

    click.echo("\n" + output)
    click.echo("\nstored in record")


# ---------------------------------------------------------------------------
# workbench promote
# ---------------------------------------------------------------------------

@cli.command("promote")
@click.argument("slug")
@click.argument("status", type=click.Choice(VALID_STATUSES))
def cmd_promote(slug: str, status: str) -> None:
    """Manually advance a detection to a given status."""
    cfg = _cfg()
    d = _require(slug, cfg)
    old = d.status
    d.status = status
    update(cfg.db_path, d)
    click.echo(f"{slug}  {old} -> {status}")


# ---------------------------------------------------------------------------
# workbench show
# ---------------------------------------------------------------------------

@cli.command("show")
@click.argument("slug")
def cmd_show(slug: str) -> None:
    """Show all fields for a detection record."""
    cfg = _cfg()
    d = _require(slug, cfg)

    fields = [
        ("slug", d.slug),
        ("technique", d.technique_id),
        ("tactic", d.tactic or ""),
        ("status", d.status),
        ("data_source", d.data_source or ""),
        ("threat_context", d.threat_context or ""),
        ("sigma_rule_path", d.sigma_rule_path or ""),
        ("test_data_path", d.test_data_path or ""),
        ("validation_status", d.validation_status or ""),
        ("created_at", d.created_at),
        ("updated_at", d.updated_at),
    ]
    for label, val in fields:
        click.echo(f"  {label:<20} {val}")

    if d.hypothesis:
        click.echo(f"\n  hypothesis:\n{_indent(d.hypothesis)}")
    if d.critique_output:
        click.echo(f"\n  critique:\n{_indent(d.critique_output)}")
    if d.notes:
        click.echo(f"\n  notes:\n{_indent(d.notes)}")


# ---------------------------------------------------------------------------
# workbench lookup
# ---------------------------------------------------------------------------

@cli.command("lookup")
@click.argument("technique_id", required=False)
@click.option("--list", "-l", "list_all_flag", is_flag=True, default=False,
              help="List all known techniques")
def cmd_lookup(technique_id: Optional[str], list_all_flag: bool) -> None:
    """Look up ATT&CK technique data sources and log fields."""
    from .lookup import get_technique, list_techniques, format_technique

    if list_all_flag:
        for tid, name, tactics in list_techniques():
            click.echo(f"  {tid:<15} {name}  [{', '.join(tactics)}]")
        return

    if not technique_id:
        click.echo("error: provide a technique ID or --list", err=True)
        sys.exit(1)

    entry = get_technique(technique_id)
    if not entry:
        click.echo(f"error: '{technique_id}' not in lookup table", err=True)
        click.echo("  run 'workbench lookup --list' to see known techniques", err=True)
        sys.exit(1)

    click.echo(format_technique(technique_id.upper(), entry))


def _indent(text: str, prefix: str = "    ") -> str:
    return "\n".join(prefix + line for line in text.splitlines())
