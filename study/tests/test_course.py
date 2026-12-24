"""
Tests for how the course's files become lessons (services/course.py).
Cases: TC-COURSE-001 to TC-COURSE-003
"""

from pathlib import Path

import pytest
from conftest import Sample
from services.course import load_lessons

pytestmark = [pytest.mark.course]


def test_tc_course_001_order(sample: Sample):
    """TC-COURSE-001: Days come by number, then the reference documents; a day without a README is skipped."""
    lessons = load_lessons(sample.settings)
    assert [lesson.slug for lesson in lessons] == sample.slugs
    first, second, glossary = lessons
    assert (first.label, first.title, first.name) == ("1", "First Steps", "Day 1: First Steps")
    assert (second.label, second.source_name) == ("10", "day10/README.md")
    assert (glossary.label, glossary.name, glossary.group) == ("", "Glossary", "reference")


def test_tc_course_002_files(sample: Sample):
    """TC-COURSE-002: A day has its own code and animations, then the ones its document links to inside the course."""
    first = load_lessons(sample.settings)[0]
    assert [path.name for path in first.code_paths] == ["template.cu", "timer.h"]
    assert [path.name for path in first.animation_paths] == ["anim.html"]


def test_tc_course_003_missing_folder(sample: Sample, tmp_path: Path):
    """TC-COURSE-003: A missing course folder gives no lessons."""
    assert load_lessons(sample.settings.model_copy(update={"course_dir": tmp_path / "missing"})) == []
