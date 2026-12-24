"""Mock exam routes: the chapters and their questions (the page itself is a static frontend file)."""

import logging

from dependencies.services import DocumentStoreDependency, ExamBankDependency
from fastapi import APIRouter, HTTPException, status
from models.exam import ExamChapter, ExamChapterSummary, ExamOverview, ExamQuestion

logger = logging.getLogger(__name__)

router = APIRouter(tags=["exam"])


@router.get(
    "/api/exam",
    status_code=status.HTTP_200_OK,
)
async def get_exam_overview(bank: ExamBankDependency) -> ExamOverview:
    """List the mock exam's chapters in course order.

    Parameters
    ----------
    bank : ExamBank
        Exam question bank.

    Returns
    -------
    ExamOverview
        Every lesson that has questions, with its question counts.
    """
    items = [
        ExamChapterSummary(
            slug=chapter.lesson.slug,
            label=chapter.lesson.label,
            title=chapter.lesson.title,
            name=chapter.lesson.name,
            group=chapter.lesson.group,
            source_name=chapter.lesson.source_name,
            question_count=len(chapter.questions),
            choice_count=sum(question.kind == "choice" for question in chapter.questions),
        )
        for chapter in bank.get_all()
    ]
    question_total = sum(item.question_count for item in items)
    logger.info("Got exam overview: chapters=%s questions=%s", len(items), question_total)
    return ExamOverview(total=len(items), question_total=question_total, items=items)


@router.get(
    "/api/exam/{lesson_slug}",
    status_code=status.HTTP_200_OK,
    responses={404: {"description": "No questions for this lesson"}},
)
def get_exam_chapter(bank: ExamBankDependency, documents: DocumentStoreDependency, lesson_slug: str) -> ExamChapter:
    """Get one lesson's practice questions.

    Parameters
    ----------
    bank : ExamBank
        Exam question bank.
    documents : DocumentStore
        The lessons' documents, to find the section of each question.
    lesson_slug : str
        Lesson slug.

    Returns
    -------
    ExamChapter
        The lesson's questions, with their answers.

    Raises
    ------
    HTTPException
        404 if the lesson is unknown or has no questions.
    """
    chapter = bank.get_one_or_none(lesson_slug)
    if chapter is None:
        logger.warning("Get exam chapter failed: not found: slug=%r", lesson_slug)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No questions for this lesson")

    document = documents.get_one_or_none(chapter.lesson)
    sections = [
        document.find_section_or_none(question.section) if document is not None else None
        for question in chapter.questions
    ]
    logger.info("Got exam chapter: slug=%s questions=%s", chapter.lesson.slug, len(chapter.questions))
    return ExamChapter(
        slug=chapter.lesson.slug,
        label=chapter.lesson.label,
        title=chapter.lesson.title,
        name=chapter.lesson.name,
        group=chapter.lesson.group,
        source_name=chapter.lesson.source_name,
        questions=[
            ExamQuestion(
                number=question.number,
                type=question.kind,
                question=question.text,
                options=list(question.options),
                answer=question.answer,
                explanation=question.explanation,
                section=section,
                section_title=question.section if section is not None else None,
            )
            for question, section in zip(chapter.questions, sections, strict=True)
        ],
    )
