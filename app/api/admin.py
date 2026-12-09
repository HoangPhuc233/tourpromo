from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.api.deps import Actor, DbSession, Service
from app.models import AuditLog, Campaign, Voucher
from app.schemas.admin import (
    AuditOut,
    CampaignCreate,
    CampaignOut,
    CampaignUpdate,
    VoucherCreate,
    VoucherOut,
)
from app.schemas.contract import PromoQuote, QuoteRequest
from app.services.promo import audit

router = APIRouter(prefix="/admin", tags=["admin (nhân viên)"])


def _campaign(db, campaign_id: int) -> Campaign:
    c = db.get(Campaign, campaign_id)
    if c is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy chiến dịch")
    return c


@router.get("/campaigns", response_model=list[CampaignOut])
def list_campaigns(_: Actor, db: DbSession) -> list[Campaign]:
    return list(db.scalars(select(Campaign).order_by(Campaign.id.desc())))


@router.post("/campaigns", response_model=CampaignOut, status_code=status.HTTP_201_CREATED)
def create_campaign(body: CampaignCreate, actor: Actor, db: DbSession) -> Campaign:
    campaign = Campaign(**body.model_dump(), spent_vnd=0, is_active=True)
    db.add(campaign)
    db.flush()
    audit(db, actor, "create", "campaign", campaign.id, body.model_dump(mode="json"))
    db.commit()
    db.refresh(campaign)
    return campaign


@router.patch("/campaigns/{campaign_id}", response_model=CampaignOut)
def update_campaign(
    campaign_id: int, body: CampaignUpdate, actor: Actor, db: DbSession
) -> Campaign:
    campaign = _campaign(db, campaign_id)
    changes = body.model_dump(exclude_unset=True, exclude_none=True)
    if "ends_on" in changes and changes["ends_on"] < campaign.starts_on:
        raise HTTPException(status_code=422, detail="Ngày kết thúc phải sau ngày bắt đầu")
    if campaign.discount_type == "percent" and changes.get("discount_value", 0) > 100:
        raise HTTPException(status_code=422, detail="Giảm theo % không được quá 100")
    if "budget_vnd" in changes and changes["budget_vnd"] < campaign.spent_vnd:
        raise HTTPException(status_code=409, detail="Ngân sách không được thấp hơn số đã chi")
    before = {k: getattr(campaign, k) for k in changes}
    for k, v in changes.items():
        setattr(campaign, k, v)
    audit(
        db,
        actor,
        "update",
        "campaign",
        campaign.id,
        {
            "before": {k: str(v) for k, v in before.items()},
            "after": {k: str(v) for k, v in changes.items()},
        },
    )
    db.commit()
    db.refresh(campaign)
    return campaign


@router.get("/campaigns/{campaign_id}/vouchers", response_model=list[VoucherOut])
def list_vouchers(campaign_id: int, _: Actor, db: DbSession) -> list[Voucher]:
    return list(db.scalars(select(Voucher).where(Voucher.campaign_id == campaign_id)))


@router.post(
    "/campaigns/{campaign_id}/vouchers",
    response_model=VoucherOut,
    status_code=status.HTTP_201_CREATED,
)
def create_voucher(campaign_id: int, body: VoucherCreate, actor: Actor, db: DbSession) -> Voucher:
    campaign = _campaign(db, campaign_id)
    if campaign.kind != "voucher":
        raise HTTPException(status_code=409, detail="Chỉ chiến dịch loại voucher mới có mã")
    code = body.code.upper()
    if db.scalar(select(Voucher).where(Voucher.code == code)):
        raise HTTPException(status_code=409, detail="Mã đã tồn tại")
    voucher = Voucher(
        campaign_id=campaign_id,
        code=code,
        max_uses=body.max_uses,
        per_user_limit=body.per_user_limit,
        used_count=0,
    )
    db.add(voucher)
    db.flush()
    audit(db, actor, "create", "voucher", voucher.id, {"code": code, "campaign_id": campaign_id})
    db.commit()
    db.refresh(voucher)
    return voucher


@router.post("/preview", response_model=PromoQuote)
def preview(body: QuoteRequest, _: Actor, svc: Service) -> PromoQuote:
    """Xem trước giá: nhân viên thử một đơn giả định trước khi bật chiến dịch."""
    return svc.quote(body)


@router.get("/audit", response_model=list[AuditOut])
def audit_log(_: Actor, db: DbSession, limit: int = Query(default=50, le=500)) -> list[AuditLog]:
    return list(db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(limit)))
