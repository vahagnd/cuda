"""
API tests for the mock exam: the page, its routes and the question bank.
Cases: TC-EXAM-001 to TC-EXAM-005
"""

import json
from pathlib import Path

import pytest
from conftest import Sample
from fastapi.testclient import TestClient
from services.catalog import CourseCatalog
from services.exam import ExamBank

pytestmark = [pytest.mark.exam]


def test_tc_exam_001_page(client: TestClient):
    """TC-EXAM-001: Exam page - static and uncached like the other frontend files."""
    response = client.get("/exam.html")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert response.headers["cache-control"] == "no-cache"
    assert "js/exam.js" in response.text


def test_tc_exam_002_overview(client: TestClient, sample: Sample):
    """TC-EXAM-002: Exam overview - the lessons with questions, in course order, with their counts."""
    body = client.get("/api/exam").json()
    assert (body["total"], body["question_total"]) == (1, 2)
    [item] = body["items"]
    assert (item["slug"], item["question_count"], item["choice_count"]) == (sample.slugs[0], 2, 1)


def test_tc_exam_003_chapter(client: TestClient, sample: Sample):
    """TC-EXAM-003: Exam chapter - questions numbered from 1, with their answers and sections."""
    body = client.get(f"/api/exam/{sample.slugs[0]}").json()
    choice, written = body["questions"]
    assert (choice["number"], choice["type"], choice["options"], choice["answer"]) == (1, "choice", ["a", "b"], 1)
    assert (written["number"], written["type"], written["answer"]) == (2, "open", "Because.")
    assert (written["section"], written["section_title"]) == (2, "Second Part")
    assert (choice["section"], choice["section_title"]) == (None, None)  # a heading that doesn't exist


def test_tc_exam_004_chapter_not_found(client: TestClient, sample: Sample):
    """TC-EXAM-004: Exam chapter - unknown slug, or a lesson without questions, is 404."""
    for slug in ("nope", sample.slugs[1]):
        response = client.get(f"/api/exam/{slug}")
        assert response.status_code == 404
        assert response.json()["detail"] == "No questions for this lesson"


def test_tc_exam_005_broken_entries_skipped(catalog: CourseCatalog, sample: Sample, tmp_path: Path):
    """TC-EXAM-005: Questions file - broken entries are skipped, the rest are numbered in order."""
    questions_file = tmp_path / "exam.json"
    questions_file.write_text(
        json.dumps(
            {
                sample.keys[0]: [
                    {"type": "choice", "question": "Q?", "options": ["a", "b"], "answer": 2},  # answer out of range
                    {"type": "choice", "question": "Q?", "options": ["a", "b"], "answer": True},  # not an index
                    {"type": "open", "question": "Q?", "answer": "  "},  # empty model answer
                    {"type": "essay", "question": "Q?", "answer": "x"},  # unknown type
                    {"type": "choice", "question": "Pick", "options": ["a", " b "], "answer": 1, "section": " Intro "},
                    {"type": "open", "question": "Explain", "answer": "Because.", "section": 3},
                ],
                "no such lesson": [{"type": "open", "question": "Q?", "answer": "x"}],
                sample.keys[1]: "not a list",
            },
        ),
        encoding="utf-8",
    )
    bank = ExamBank(catalog, questions_file)
    assert [chapter.lesson.slug for chapter in bank.get_all()] == [sample.slugs[0]]
    first, second = bank.get_all()[0].questions
    assert (first.number, first.kind, first.options, first.answer, first.section) == (
        1,
        "choice",
        ("a", "b"),
        1,
        "Intro",
    )
    assert (second.number, second.kind, second.answer, second.section) == (2, "open", "Because.", None)
    assert ExamBank(catalog, tmp_path / "missing.json").get_all() == []
