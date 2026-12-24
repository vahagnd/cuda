"""
Tests on the real course and the app's own data files. After an update of the course, a failure here shows what in
data/ or services/course.py has to follow.
Cases: TC-CONTENT-001 to TC-CONTENT-006
"""

import logging
import re

import pytest
from services.catalog import CourseCatalog, get_course_catalog
from services.course import REFERENCES
from services.documents import DocumentStore
from services.exam import ExamBank
from services.prerequisites import PrerequisiteBank
from settings import study_settings

pytestmark = [pytest.mark.content]


@pytest.fixture(scope="module")
def course() -> CourseCatalog:
    return get_course_catalog()


@pytest.fixture(scope="module")
def store(course: CourseCatalog) -> DocumentStore:
    return DocumentStore(course, study_settings.course_dir)


def test_tc_content_001_lessons(course: CourseCatalog):
    """TC-CONTENT-001: The 15 days in order, then every reference document."""
    slugs = [lesson.slug for lesson in course.get_all()]
    assert slugs == [f"day{number:02}" for number in range(1, 16)] + [slug for slug, _, _ in REFERENCES]


def test_tc_content_002_links_and_images(
    course: CourseCatalog,
    store: DocumentStore,
    caplog: pytest.LogCaptureFixture,
):
    """TC-CONTENT-002: Every link inside the course leads somewhere, and every image exists."""
    html = {lesson.slug: store.get_one_or_none(lesson).html for lesson in course.get_all()}
    warnings = [record.getMessage() for record in caplog.records if record.levelno >= logging.WARNING]
    assert warnings == []  # a dead link or a missing image is logged
    ids = {slug: set(re.findall(r'id="([^"]+)"', text)) for slug, text in html.items()}
    broken = [
        (slug, target, anchor)
        for slug, text in html.items()
        for target, anchor in re.findall(r'data-lesson="([^"]+)" data-anchor="([^"]+)"', text)
        if f"doc-{anchor}" not in ids[target]
    ]
    assert broken == []


def test_tc_content_003_videos(course: CourseCatalog, store: DocumentStore):
    """TC-CONTENT-003: Every video has a channel, a length and a section that exists."""
    videos = [(lesson, video) for lesson in course.get_all() for video in lesson.videos]
    assert videos
    for lesson, video in videos:
        assert video.channel, video.title
        assert video.duration, video.title
        assert store.get_one_or_none(lesson).find_section_or_none(video.section), (lesson.slug, video.section)


def test_tc_content_004_exam(course: CourseCatalog, store: DocumentStore):
    """TC-CONTENT-004: The 40 theory questions, word for word and under the day FINAL.md gives, each with a section."""
    source = (study_settings.course_dir / "FINAL.md").read_text(encoding="utf-8")
    pattern = r'<a id="q\d+"></a>\*\*Q(\d+)\.\*\* (.+?) \*\(\[[^\]]+\]\((day\d+)/README\.md\)\)\*'
    expected = {(day, f"**Q{number}.** {text}") for number, text, day in re.findall(pattern, source)}
    assert len(expected) == 40
    chapters = ExamBank(course, study_settings.exam_file).get_all()
    questions = [(chapter.lesson, question) for chapter in chapters for question in chapter.questions]
    assert len(questions) == 40
    assert {(lesson.slug, question.text) for lesson, question in questions} == expected
    for lesson, question in questions:
        assert store.get_one_or_none(lesson).find_section_or_none(question.section), (lesson.slug, question.section)


def test_tc_content_005_days_with_code(course: CourseCatalog):
    """TC-CONTENT-005: Every day opens the Code tab on its own template."""
    days = [lesson for lesson in course.get_all() if lesson.group == "days"]
    assert all(lesson.code_paths[0].name == "template.cu" for lesson in days)


def test_tc_content_006_prerequisites(course: CourseCatalog, caplog: pytest.LogCaptureFixture):
    """TC-CONTENT-006: Every topic loads, names only existing lessons and has a question; the must-haves come first."""
    topics = [topic for topic, _ in PrerequisiteBank(course, study_settings.prerequisites_file).get_all()]
    assert topics
    assert [record.getMessage() for record in caplog.records if record.levelno >= logging.WARNING] == []
    assert all(topic.lessons and topic.checks for topic in topics)
    levels = [topic.level for topic in topics]
    assert levels == sorted(levels, key=["must", "helpful"].index)
