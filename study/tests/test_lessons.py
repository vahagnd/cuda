"""
API tests for the lesson routes.
Cases: TC-LESSONS-001 to TC-LESSONS-004
"""

import pytest
from conftest import Sample
from fastapi.testclient import TestClient

pytestmark = [pytest.mark.lessons]


def test_tc_lessons_001_list_lessons(client: TestClient, sample: Sample):
    """TC-LESSONS-001: List lessons - every lesson in course order, with its video count."""
    response = client.get("/api/lessons")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(sample.slugs)
    assert [item["slug"] for item in body["items"]] == sample.slugs
    assert [item["video_count"] for item in body["items"]] == [2, 0, 0]


def test_tc_lessons_002_get_lesson(client: TestClient):
    """TC-LESSONS-002: Get lesson - its document, videos with their section, code files and animations."""
    response = client.get("/api/lessons/day01")
    assert response.status_code == 200
    body = response.json()
    assert [section["number"] for section in body["document"]["sections"]] == [1, 2, 3]
    assert body["document"]["html"].startswith("<section")
    assert [video["section"] for video in body["videos"]] == [2, None]
    assert body["code_files"] == [{"number": 1, "name": "day01/template.cu"}, {"number": 2, "name": "common/timer.h"}]
    assert body["animations"] == [{"number": 1, "name": "day01/anim.html"}]


def test_tc_lessons_003_get_code_file(client: TestClient):
    """TC-LESSONS-003: Get code file - plain text and escaped, highlighted HTML; an unknown one is 404."""
    body = client.get("/api/lessons/day01/code/1").json()
    assert (body["name"], body["text"]) == ("day01/template.cu", "int main() { return 1 < 2; }\n")
    assert "&lt;" in body["html"]
    for url in ("day01/code/0", "day01/code/3", "nope/code/1"):
        assert client.get(f"/api/lessons/{url}").status_code == 404, url


def test_tc_lessons_004_get_lesson_not_found(client: TestClient):
    """TC-LESSONS-004: Get lesson - unknown slug is 404."""
    response = client.get("/api/lessons/nope")
    assert response.status_code == 404
    assert response.json()["detail"] == "Lesson not found"
