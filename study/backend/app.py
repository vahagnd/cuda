"""FastAPI application entrypoint: the API, the media routes and the static frontend."""

import logging
import time

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from routers import init_routers
from settings import study_settings

app = FastAPI(title="CUDA Study")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("middleware")


@app.middleware("http")
async def log_requests(request: Request, call_next):  # noqa: ANN001, ANN201
    """Log each API request with its status code and processing time."""
    start = time.time()
    response = await call_next(request)
    # Frontend files: always revalidate (cheap, ETag-based), so a reload picks up edited JS/CSS at once.
    if not request.url.path.startswith(("/api/", "/media/")):
        response.headers.setdefault("Cache-Control", "no-cache")
    # Images would flood the log; only API calls are logged here.
    if request.url.path.startswith("/api/"):
        logger.info("%s %s %s %.3fs", request.method, request.url.path, response.status_code, time.time() - start)
    return response


init_routers(app=app)

# Mounted last, so the API and media routes take priority over the static files.
app.mount("/", StaticFiles(directory=study_settings.frontend_dir, html=True), name="frontend")
