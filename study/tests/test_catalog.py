"""
Tests for the course catalog, on the sample course.
Cases: TC-CATALOG-001 to TC-CATALOG-004
"""

from pathlib import Path

import pytest
from conftest import Sample
from services.catalog import CourseCatalog
from services.entries import LessonEntry

pytestmark = [pytest.mark.catalog]


def _lesson(slug: str) -> LessonEntry:
    return LessonEntry(key=slug, slug=slug, label="1", title=slug, name=slug, group="1", document_path=Path("x.md"))


def test_tc_catalog_001_order_and_lookup(catalog: CourseCatalog, sample: Sample):
    """TC-CATALOG-001: Lessons keep the course order and are found by slug."""
    assert [lesson.slug for lesson in catalog.get_all()] == sample.slugs
    assert catalog.get_one_or_none(sample.slugs[1]) is catalog.get_all()[1]
    assert catalog.get_one_or_none("nope") is None


def test_tc_catalog_002_duplicate_slugs():
    """TC-CATALOG-002: A lesson whose slug repeats an earlier one is skipped."""
    first, again, other = _lesson("a"), _lesson("a"), _lesson("b")
    assert CourseCatalog([first, again, other]).get_all() == [first, other]
    assert CourseCatalog([]).get_all() == []


def test_tc_catalog_003_videos(catalog: CourseCatalog, sample: Sample):
    """TC-CATALOG-003: The first lesson has its two videos, numbered from 1; others have none."""
    lesson = catalog.get_one_or_none(sample.slugs[0])
    assert [video.number for video in lesson.videos] == [1, 2]
    assert catalog.get_video_or_none(lesson, 2) is lesson.videos[1]
    assert catalog.get_video_or_none(lesson, 3) is None
    assert catalog.get_one_or_none(sample.slugs[1]).videos == []


def test_tc_catalog_004_keys(catalog: CourseCatalog, sample: Sample):
    """TC-CATALOG-004: Every lesson has its data-file key and a name."""
    assert [lesson.key for lesson in catalog.get_all()] == sample.keys
    assert all(lesson.name and lesson.title for lesson in catalog.get_all())
