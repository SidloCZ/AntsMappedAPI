"""
Entry point for hosting (Hugging Face Spaces, Docker or a plain server).

Run with:  uvicorn app:app --host 0.0.0.0 --port 7860
       or: python app.py   (port from the PORT environment variable, default 7860)

Data paths are resolved inside api_server.py relative to the project root,
so the working directory does not matter.
"""

import os

from option_2b_image_api.api_server import app

__all__ = ["app"]

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "7860")))
