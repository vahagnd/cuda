"""Local development runner."""

import uvicorn
from settings import study_settings

if __name__ == "__main__":
    uvicorn.run("app:app", host=study_settings.host, port=study_settings.port, reload=True)
