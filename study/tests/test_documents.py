"""
Tests for the rendering of the Markdown documents.
Cases: TC-DOCUMENTS-001 to TC-DOCUMENTS-006
"""

import os
from pathlib import Path

import pytest
from services.catalog import CourseCatalog
from services.documents import Document, DocumentStore, make_anchor
from services.entries import LessonEntry

pytestmark = [pytest.mark.documents]


@pytest.fixture
def day(catalog: CourseCatalog, documents: DocumentStore) -> Document:
    return documents.get_one_or_none(catalog.get_one_or_none("day01"))


def test_tc_documents_001_sections(day: Document):
    """TC-DOCUMENTS-001: One section per "##" heading, after the title and introduction."""
    assert day.sections == ("First Steps", "Second Part", "Second Part")
    assert day.html.count('<section class="doc-section"') == 3
    assert day.find_section_or_none("second part") == 2
    assert day.find_section_or_none("nope") is None
    assert day.find_section_or_none(None) is None


def test_tc_documents_002_anchors(day: Document):
    """TC-DOCUMENTS-002: Heading ids follow GitHub's rules, prefixed; a repeated heading gets a number."""
    assert make_anchor("Functions · Ֆունկցիաներ") == "functions--ֆունկցիաներ"
    assert make_anchor("🖥 No CUDA GPU? Start here") == "-no-cuda-gpu-start-here"
    for anchor in ("doc-second-part", "doc-second-part-1", "doc-ֆունկցիաներ--x"):
        assert f'id="{anchor}"' in day.html


def test_tc_documents_003_links(day: Document):
    """TC-DOCUMENTS-003: Course links open in the app, web links in a new tab, anything else goes nowhere."""
    assert 'href="#/glossary" data-lesson="glossary" data-anchor="second-term"' in day.html
    assert 'data-lesson="day01" data-anchor="second-part"' in day.html
    assert 'data-code="1"' in day.html
    assert 'data-code="2"' in day.html
    assert 'href="/media/lessons/day01/animations/1" data-animation="1"' in day.html
    assert '<a href="https://example.com" target="_blank" rel="noopener">' in day.html
    assert '<a href="https://example.com/x" target="_blank"' in day.html  # a bare URL
    assert day.html.count('class="dead-link"') == 2  # outside the course, and a file the app doesn't show
    assert "template.cu as plain text" in day.html  # not taken for a web address


def test_tc_documents_004_blocks(day: Document):
    """TC-DOCUMENTS-004: Tables scroll, code is highlighted and escaped, <details> is kept."""
    assert '<div class="table-scroll"><table>' in day.html
    assert '<pre class="code"><code><span' in day.html
    assert "&lt;" in day.html
    assert "<details>" in day.html


def test_tc_documents_005_images(day: Document):
    """TC-DOCUMENTS-005: Only images the document shows, and that exist, are listed."""
    assert list(day.images) == ["day01/pic.svg"]
    assert 'src="/media/lessons/day01/images/day01/pic.svg"' in day.html


def test_tc_documents_006_changed_file(tmp_path: Path):
    """TC-DOCUMENTS-006: A document is rendered once, and again when its file changes; a missing file gives None."""
    path = tmp_path / "a.md"
    path.write_text("# A\n", encoding="utf-8")
    lesson = LessonEntry(key="a", slug="a", label="", title="A", name="A", group="", document_path=path)
    store = DocumentStore(CourseCatalog([lesson]), tmp_path)
    first = store.get_one_or_none(lesson)
    assert store.get_one_or_none(lesson) is first
    path.write_text("# A\n\n## B\n", encoding="utf-8")
    os.utime(path, ns=(first.version + 10**9, first.version + 10**9))
    assert store.get_one_or_none(lesson).sections == ("A", "B")
    path.unlink()
    assert store.get_one_or_none(lesson) is None
