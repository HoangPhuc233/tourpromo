from fastapi import APIRouter, Depends, status

from app.api.deps import Service, require_internal_key
from app.schemas.contract import PromoQuote, QuoteRequest, RedeemRequest, RedeemResult

router = APIRouter(
    prefix="/internal",
    tags=["internal (TourHub gọi)"],
    dependencies=[Depends(require_internal_key)],
)


@router.post("/quote", response_model=PromoQuote)
def quote(body: QuoteRequest, svc: Service) -> PromoQuote:
    return svc.quote(body)


@router.post("/redeem", response_model=RedeemResult)
def redeem(body: RedeemRequest, svc: Service) -> RedeemResult:
    """Áp mã cho một đơn. Gửi lại cùng idempotency_key trả về kết quả cũ."""
    return svc.redeem(body)


@router.post("/redemptions/{redemption_id}/release", status_code=status.HTTP_204_NO_CONTENT)
def release(redemption_id: str, svc: Service) -> None:
    svc.release(redemption_id)
