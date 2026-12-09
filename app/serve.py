"""Chạy khi deploy: API ở /api, giao diện React (đã build) ở /.

Một service, một domain, không cần CORS.

uvicorn app.serve:app
"""

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.main import app as api

STATIC_DIR = Path(os.getenv("STATIC_DIR", Path(__file__).resolve().parents[1] / "web" / "dist"))


class SPAStaticFiles(StaticFiles):
    """Đường dẫn như /campaigns/1 là route của React, không phải file: trả index.html."""

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                return await super().get_response("index.html", scope)
            raise


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/api", api)
if STATIC_DIR.is_dir():
    app.mount("/", SPAStaticFiles(directory=STATIC_DIR, html=True), name="web")
