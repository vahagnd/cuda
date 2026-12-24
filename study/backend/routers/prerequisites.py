"""Prerequisites route: the topics to know before the course (the page itself is a static frontend file)."""

import logging

from dependencies.services import PrerequisiteBankDependency
from fastapi import APIRouter, status
from models.prerequisites import PrerequisiteCheck, PrerequisiteLesson, PrerequisiteList, PrerequisiteTopic

logger = logging.getLogger(__name__)

router = APIRouter(tags=["prerequisites"])


@router.get(
    "/api/prerequisites",
    status_code=status.HTTP_200_OK,
)
async def get_prerequisites(bank: PrerequisiteBankDependency) -> PrerequisiteList:
    """List the topics to know before the course.

    Parameters
    ----------
    bank : PrerequisiteBank
        Prerequisite topics.

    Returns
    -------
    PrerequisiteList
        Every topic with its text, self-check questions and the lessons that use it.
    """
    items = [
        PrerequisiteTopic(
            key=topic.key,
            title=topic.title,
            level=topic.level,
            text=topic.text,
            lessons=[PrerequisiteLesson(slug=item.slug, label=item.label, name=item.name) for item in lessons],
            checks=[PrerequisiteCheck(question=check.question, answer=check.answer) for check in topic.checks],
        )
        for topic, lessons in bank.get_all()
    ]
    logger.info("Got prerequisites: topics=%s", len(items))
    return PrerequisiteList(total=len(items), items=items)
