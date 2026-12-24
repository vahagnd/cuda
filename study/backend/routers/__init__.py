"""Routes module."""

from fastapi import FastAPI

from routers import (
    exam,
    health,
    lessons,
    media,
    prerequisites,
)


def init_routers(app: FastAPI):  # noqa: ANN201
    """Register all routers on the application."""
    # Routers registered first have priority in the event of route conflicts.
    app.include_router(lessons.router)
    app.include_router(media.router)
    # The Mock Exam API (its page, exam.html, is served by the static frontend mount).
    app.include_router(exam.router)
    # The same for the Prerequisites page, prerequisites.html.
    app.include_router(prerequisites.router)

    # Service
    app.include_router(health.router)
