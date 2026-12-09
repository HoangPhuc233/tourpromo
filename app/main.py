from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import admin, internal
from app.services.promo import PromoError

app = FastAPI(title="TourPromo API", version="0.1.0")
app.include_router(internal.router)
app.include_router(admin.router)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.exception_handler(PromoError)
def promo_error_handler(_: Request, exc: PromoError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
