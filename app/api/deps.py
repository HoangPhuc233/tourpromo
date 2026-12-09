import secrets
from typing import Annotated
from urllib.parse import unquote

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.services.promo import PromoService

DbSession = Annotated[Session, Depends(get_db)]


def get_service(db: DbSession) -> PromoService:
    return PromoService(db)


Service = Annotated[PromoService, Depends(get_service)]


def require_internal_key(x_internal_key: Annotated[str | None, Header()] = None) -> None:
    if not x_internal_key or not secrets.compare_digest(
        x_internal_key, get_settings().internal_api_key
    ):
        raise HTTPException(status_code=401, detail="Sai hoặc thiếu X-Internal-Key")


def require_admin(
    x_admin_key: Annotated[str | None, Header()] = None,
    x_actor: Annotated[str | None, Header(max_length=400)] = None,
) -> str:
    """Trả về tên người thao tác để ghi nhật ký."""
    if not x_admin_key or not secrets.compare_digest(x_admin_key, get_settings().admin_api_key):
        raise HTTPException(status_code=401, detail="Sai hoặc thiếu X-Admin-Key")
    # Giao diện gửi tên đã mã hoá URL (header chỉ nhận ASCII) để giữ được tiếng Việt có dấu.
    name = unquote(x_actor).strip()[:80] if x_actor else ""
    return name or "admin"


Actor = Annotated[str, Depends(require_admin)]
