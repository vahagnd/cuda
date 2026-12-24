"""
API tests for the prerequisites: the page, its route and the topics file.
Cases: TC-PREREQUISITES-001 to TC-PREREQUISITES-003
"""

import json
from pathlib import Path

import pytest
from conftest import Sample
from fastapi.testclient import TestClient
from services.catalog import CourseCatalog
from services.prerequisites import PrerequisiteBank

pytestmark = [pytest.mark.prerequisites]


def test_tc_prerequisites_001_page(client: TestClient):
    """TC-PREREQUISITES-001: Prerequisites page - static and uncached like the other frontend files."""
    response = client.get("/prerequisites.html")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"
    assert "js/prerequisites.js" in response.text


def test_tc_prerequisites_002_topics(client: TestClient, sample: Sample):
    """TC-PREREQUISITES-002: Topics - in the file's order, with their questions and the lessons that exist."""
    body = client.get("/api/prerequisites").json()
    assert body["total"] == 2
    first, second = body["items"]
    assert (first["key"], first["title"], first["level"], first["text"]) == ("bits", "Bits", "must", "Text.")
    assert [lesson["slug"] for lesson in first["lessons"]] == [sample.slugs[0]]  # the unknown one is left out
    assert first["checks"] == [{"question": "Q?", "answer": "A."}]
    assert (second["key"], second["lessons"], second["checks"]) == ("floats", [], [])


def test_tc_prerequisites_003_broken_entries_skipped(catalog: CourseCatalog, tmp_path: Path):
    """TC-PREREQUISITES-003: Topics file - broken and repeated entries are skipped; no file gives no topics."""
    good = {"key": "a", "title": "A", "level": "must", "text": "Text."}
    entries = [good, {**good, "title": "Again"}, {**good, "key": "b", "level": "maybe"}, "text", {"key": "c"}]
    prerequisites_file = tmp_path / "prerequisites.json"
    prerequisites_file.write_text(json.dumps(entries), encoding="utf-8")
    assert [topic.title for topic, _ in PrerequisiteBank(catalog, prerequisites_file).get_all()] == ["A"]
    assert PrerequisiteBank(catalog, tmp_path / "missing.json").get_all() == []
