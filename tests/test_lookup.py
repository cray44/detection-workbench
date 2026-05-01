"""Tests for technique lookup — no API calls, no external dependencies."""
import pytest
from click.testing import CliRunner

from detection_workbench.cli import cli
from detection_workbench.lookup import get_technique, list_techniques, format_technique


@pytest.fixture
def runner():
    return CliRunner()


def test_get_known_technique():
    entry = get_technique("T1071.004")
    assert entry is not None
    assert "name" in entry
    assert "DNS" in entry["name"]


def test_get_case_insensitive():
    assert get_technique("t1071.004") is not None


def test_get_unknown_returns_none():
    assert get_technique("T9999.999") is None


def test_list_techniques_returns_all():
    results = list_techniques()
    ids = [t[0] for t in results]
    assert "T1071.004" in ids
    assert "T1003.001" in ids
    assert "T1558.003" in ids
    assert len(results) >= 9


def test_format_technique_contains_key_sections():
    entry = get_technique("T1071.004")
    output = format_technique("T1071.004", entry)
    assert "T1071.004" in output
    assert "log sources" in output
    assert "zeek_dns" in output
    assert "query" in output


def test_lookup_command_known(runner):
    r = runner.invoke(cli, ["lookup", "T1071.004"])
    assert r.exit_code == 0
    assert "DNS" in r.output
    assert "zeek_dns" in r.output


def test_lookup_command_list(runner):
    r = runner.invoke(cli, ["lookup", "--list"])
    assert r.exit_code == 0
    assert "T1071.004" in r.output
    assert "T1003.001" in r.output


def test_lookup_command_unknown(runner):
    r = runner.invoke(cli, ["lookup", "T9999.999"])
    assert r.exit_code == 1
    assert "not in lookup table" in r.output


def test_lookup_command_no_args(runner):
    r = runner.invoke(cli, ["lookup"])
    assert r.exit_code == 1
    assert "provide a technique ID" in r.output


def test_lookup_data_sources_present():
    for tid, name, tactics in list_techniques():
        entry = get_technique(tid)
        assert "data_sources" in entry, f"{tid} missing data_sources"
        assert "log_sources" in entry, f"{tid} missing log_sources"
