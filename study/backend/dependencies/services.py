"""Service dependencies."""

from typing import Annotated

from fastapi.params import Depends
from services.catalog import CourseCatalog, get_course_catalog
from services.documents import DocumentStore, get_document_store
from services.exam import ExamBank, get_exam_bank
from services.prerequisites import PrerequisiteBank, get_prerequisite_bank


async def get_catalog() -> CourseCatalog:
    """Provide the course catalog.

    Returns
    -------
    CourseCatalog
        The shared catalog of the course's lessons.
    """
    return get_course_catalog()


CatalogDependency = Annotated[
    CourseCatalog,
    Depends(get_catalog),
]


async def get_documents() -> DocumentStore:
    """Provide the document store.

    Returns
    -------
    DocumentStore
        The shared store of the lessons' rendered documents.
    """
    return get_document_store()


DocumentStoreDependency = Annotated[
    DocumentStore,
    Depends(get_documents),
]


async def get_exam() -> ExamBank:
    """Provide the mock exam's question bank.

    Returns
    -------
    ExamBank
        The shared bank of practice questions.
    """
    return get_exam_bank()


ExamBankDependency = Annotated[
    ExamBank,
    Depends(get_exam),
]


async def get_prerequisites() -> PrerequisiteBank:
    """Provide the prerequisite topics.

    Returns
    -------
    PrerequisiteBank
        The shared list of topics to know before the course.
    """
    return get_prerequisite_bank()


PrerequisiteBankDependency = Annotated[
    PrerequisiteBank,
    Depends(get_prerequisites),
]
