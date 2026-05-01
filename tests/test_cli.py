"""CLI integration tests — no Claude API calls, no sigma-to-spl required."""
import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from detection_workbench.cli import cli


@pytest.fixture
def runner(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return CliRunner()


def test_init(runner, tmp_path):
    r = runner.invoke(cli, ["init"])
    assert r.exit_code == 0
    assert (tmp_path / ".workbench.yml").exists()


def test_init_idempotent(runner, tmp_path):
    runner.invoke(cli, ["init"])
    r = runner.invoke(cli, ["init"])
    assert "already exists" in r.output


def test_new_and_status(runner):
    r = runner.invoke(cli, ["new", "T1071.004", "--slug", "dns-test",
                             "--hypothesis", "long subdomain labels"])
    assert r.exit_code == 0
    assert "created" in r.output

    r = runner.invoke(cli, ["status"])
    assert "dns-test" in r.output
    assert "T1071.004" in r.output
    assert "IDEA" in r.output


def test_new_duplicate_slug_fails(runner):
    runner.invoke(cli, ["new", "T1071.004", "--slug", "dup", "--hypothesis", "h"])
    r = runner.invoke(cli, ["new", "T1071.004", "--slug", "dup", "--hypothesis", "h"])
    assert r.exit_code == 1
    assert "already exists" in r.output


def test_show(runner):
    runner.invoke(cli, ["new", "T1078.004", "--slug", "aws-test",
                         "--hypothesis", "anomalous IAM policy attachment",
                         "--tactic", "privilege-escalation"])
    r = runner.invoke(cli, ["show", "aws-test"])
    assert r.exit_code == 0
    assert "T1078.004" in r.output
    assert "privilege-escalation" in r.output
    assert "anomalous IAM policy attachment" in r.output


def test_show_missing(runner):
    r = runner.invoke(cli, ["show", "nonexistent"])
    assert r.exit_code == 1


def test_promote(runner):
    runner.invoke(cli, ["new", "T1003.001", "--slug", "lsass-test",
                         "--hypothesis", "process access to lsass.exe"])
    r = runner.invoke(cli, ["promote", "lsass-test", "stable"])
    assert r.exit_code == 0
    assert "stable" in r.output

    r = runner.invoke(cli, ["status"])
    assert "STABLE" in r.output


def test_status_empty(runner):
    r = runner.invoke(cli, ["status"])
    assert r.exit_code == 0
    assert "no detections" in r.output


def test_convert_no_rule_path_fails(runner):
    runner.invoke(cli, ["new", "T1071", "--slug", "no-rule",
                         "--hypothesis", "some hypothesis"])
    r = runner.invoke(cli, ["convert", "no-rule"])
    assert r.exit_code == 1
    assert "no sigma rule path" in r.output


def test_convert_missing_slug_fails(runner):
    r = runner.invoke(cli, ["convert", "does-not-exist"])
    assert r.exit_code == 1
