import tempfile
from pathlib import Path

import pytest

from detection_workbench.db import init_db, insert, get, list_all, update
from detection_workbench.models import Detection


@pytest.fixture
def db(tmp_path):
    p = tmp_path / "test.db"
    init_db(p)
    return p


def _det(**kwargs) -> Detection:
    defaults = dict(slug="test-slug", technique_id="T1071.004")
    defaults.update(kwargs)
    return Detection(**defaults)


def test_insert_and_get(db):
    d = insert(db, _det())
    assert d.id is not None
    fetched = get(db, "test-slug")
    assert fetched is not None
    assert fetched.slug == "test-slug"
    assert fetched.technique_id == "T1071.004"
    assert fetched.status == "idea"


def test_get_missing(db):
    assert get(db, "nonexistent") is None


def test_insert_duplicate_slug_raises(db):
    insert(db, _det())
    with pytest.raises(Exception):
        insert(db, _det())


def test_update(db):
    d = insert(db, _det(hypothesis="initial"))
    d.hypothesis = "updated"
    d.status = "in_progress"
    update(db, d)
    fetched = get(db, d.slug)
    assert fetched.hypothesis == "updated"
    assert fetched.status == "in_progress"


def test_list_all_empty(db):
    assert list_all(db) == []


def test_list_all_and_filter(db):
    insert(db, _det(slug="a", technique_id="T1071", status="idea"))
    insert(db, _det(slug="b", technique_id="T1078", status="testing"))
    insert(db, _det(slug="c", technique_id="T1003", status="testing"))

    all_dets = list_all(db)
    assert len(all_dets) == 3

    testing = list_all(db, status="testing")
    assert len(testing) == 2
    assert all(d.status == "testing" for d in testing)

    idea = list_all(db, status="idea")
    assert len(idea) == 1


def test_update_bumps_updated_at(db):
    d = insert(db, _det())
    original_ts = d.updated_at
    import time; time.sleep(0.01)
    d.notes = "changed"
    update(db, d)
    fetched = get(db, d.slug)
    assert fetched.updated_at >= original_ts
