"""Shared fixtures: a small sample course built in a temporary folder, and a TestClient on the app reading it.

The sample course stands in for the real one, so these tests run anywhere. The tests that pin the real course are in
``test_content.py``.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from app import app
from dependencies.services import get_catalog, get_documents, get_exam, get_prerequisites
from fastapi.testclient import TestClient
from services.catalog import CourseCatalog
from services.course import load_lessons
from services.documents import DocumentStore
from services.exam import ExamBank
from services.prerequisites import PrerequisiteBank
from settings import StudySettings, study_settings

DAY_1 = """# Day 1: First Steps

Intro with `code`, https://example.com/x and template.cu as plain text.

[terms](../GLOSSARY.md#second-term) · [here](#second-part) · [code](template.cu) · [timer](../common/timer.h) ·
[play](anim.html) · [web](https://example.com) · [secret](../../secret.txt) · [license](../LICENSE)

![A diagram](pic.svg)
![Missing](missing.svg)

## Second Part

| a | b |
|---|---|
| 1 | 2 |

```c++
__global__ void f(int *a) { a[0] = 1 < 2; }
```

### Ֆունկցիաներ · `x`

<details>
<summary>More</summary>

Inside.

</details>

## Second Part

Same heading again.
"""


@dataclass(frozen=True)
class Sample:
    """The sample course: its settings, and its lessons' slugs and data-file keys in course order.

    Day 1 has a 3-section document, two videos, two code files, an animation and exam questions. Day 2 has a
    document and a code file. The glossary is the only reference document.
    """

    settings: StudySettings
    slugs: list[str]
    keys: list[str]
    course_dir: Path


def write_text(path: Path, text: str) -> Path:
    """Write a file, making its folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture(scope="session")
def sample(tmp_path_factory: pytest.TempPathFactory) -> Sample:
    root = tmp_path_factory.mktemp("sample")
    course_dir = root / "course"
    write_text(root / "secret.txt", "outside the course")
    write_text(course_dir / "LICENSE", "MIT")
    write_text(course_dir / "GLOSSARY.md", '# Glossary\n\n<a id="q1"></a>**One**\n\n## Second Term\n\nText.\n')
    write_text(course_dir / "common" / "timer.h", "// timer\n")
    write_text(course_dir / "day01" / "README.md", DAY_1)
    write_text(course_dir / "day01" / "template.cu", "int main() { return 1 < 2; }\n")
    write_text(course_dir / "day01" / "pic.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>')
    write_text(course_dir / "day01" / "unused.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>')
    write_text(course_dir / "day01" / "anim.html", "<!DOCTYPE html><title>Play</title>")
    write_text(course_dir / "day10" / "README.md", "# Day 10: Tenth\n\nText.\n")
    write_text(course_dir / "day10" / "template.cu", "// ten\n")
    write_text(course_dir / "day11" / "notes.txt", "a day without a README")
    videos = {
        "day01": [
            {
                "youtube": "exampleVid0",
                "title": "Welcome",
                "channel": "Someone",
                "duration": 65,
                "section": "Second Part",
            },
            {"youtube": "https://youtu.be/aaaaaaaaaaa", "title": "Next Steps", "channel": "Somebody Else"},
        ],
    }
    questions = {
        "day01": [
            {
                "type": "choice",
                "question": "Pick one",
                "options": ["a", "b"],
                "answer": 1,
                "section": "No heading",
            },
            {"type": "open", "question": "Explain", "answer": "Because.", "section": "Second Part"},
        ],
    }
    prerequisites = [
        {
            "key": "bits",
            "title": "Bits",
            "level": "must",
            "text": "Text.",
            "lessons": ["day01", "nope"],
            "checks": [{"question": "Q?", "answer": "A."}],
        },
        {"key": "floats", "title": "Floats", "level": "helpful", "text": "More."},
    ]
    settings = {
        "course_dir": course_dir,
        "videos_file": write_text(root / "data" / "videos.json", json.dumps(videos)),
        "exam_file": write_text(root / "data" / "exam_questions.json", json.dumps(questions)),
        "prerequisites_file": write_text(root / "data" / "prerequisites.json", json.dumps(prerequisites)),
    }
    slugs = ["day01", "day10", "glossary"]
    return Sample(settings=study_settings.model_copy(update=settings), slugs=slugs, keys=slugs, course_dir=course_dir)


@pytest.fixture(scope="session")
def catalog(sample: Sample) -> CourseCatalog:
    return CourseCatalog(load_lessons(sample.settings), sample.settings.main_channels)


@pytest.fixture(scope="session")
def documents(sample: Sample, catalog: CourseCatalog) -> DocumentStore:
    return DocumentStore(catalog, sample.course_dir)


@pytest.fixture(scope="session")
def client(sample: Sample, catalog: CourseCatalog, documents: DocumentStore) -> Iterator[TestClient]:
    exam_bank = ExamBank(catalog, sample.settings.exam_file)
    prerequisite_bank = PrerequisiteBank(catalog, sample.settings.prerequisites_file)

    async def get_test_catalog() -> CourseCatalog:
        return catalog

    async def get_test_documents() -> DocumentStore:
        return documents

    async def get_test_exam() -> ExamBank:
        return exam_bank

    async def get_test_prerequisites() -> PrerequisiteBank:
        return prerequisite_bank

    app.dependency_overrides[get_catalog] = get_test_catalog
    app.dependency_overrides[get_documents] = get_test_documents
    app.dependency_overrides[get_exam] = get_test_exam
    app.dependency_overrides[get_prerequisites] = get_test_prerequisites
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        test_client.close()
        app.dependency_overrides.clear()
