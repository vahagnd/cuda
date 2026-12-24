"""Health check route."""

from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check():  # noqa: ANN201
    """Health check endpoint."""
    return {"status": "ok"}
