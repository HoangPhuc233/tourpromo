from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import admin, internal
from app.db import get_db
from app.observability import setup_observability
from app.services.promo import PromoError

app = FastAPI(title="TourPromo API", version="0.2.0")
setup_observability(app, "tourpromo")
app.include_router(internal.router)
app.include_router(admin.router)


@app.get("/health", tags=["health"])
def health(db: Annotated[Session, Depends(get_db)], response: Response) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        response.status_code = 503
        return {"status": "error", "database": "unreachable"}
    return {"status": "ok", "database": "ok"}


@app.exception_handler(PromoError)
def promo_error_handler(_: Request, exc: PromoError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
