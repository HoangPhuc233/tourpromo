"""Nghiệp vụ dùng database: báo giá, áp mã (redeem), trả mã (release), ghi nhật ký."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, Campaign, Redemption, Voucher
from app.schemas.contract import PromoQuote, QuoteRequest, RedeemRequest, RedeemResult
from app.services.rules import Context, Outcome, best_offer


class PromoError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def audit(db: Session, actor: str, action: str, entity: str, entity_id, data: dict) -> None:
    db.add(AuditLog(actor=actor, action=action, entity=entity, entity_id=str(entity_id), data=data))


class PromoService:
    def __init__(self, db: Session, today: date | None = None) -> None:
        self.db = db
        self.today = today or date.today()

    def _evaluate(self, req: QuoteRequest | RedeemRequest, lock: bool = False) -> Outcome:
        code = req.promo_code.strip().upper() if req.promo_code else None
        stmt = select(Campaign).where(Campaign.is_active.is_(True), Campaign.kind != "voucher")
        if lock:
            stmt = stmt.with_for_update()
        campaigns = list(self.db.scalars(stmt))

        voucher = None
        user_uses = 0
        if code:
            vstmt = select(Voucher).where(Voucher.code == code)
            if lock:
                vstmt = vstmt.with_for_update()
            voucher = self.db.scalar(vstmt)
            if voucher is not None:
                if lock:  # khoá luôn chiến dịch của voucher để giữ đúng ngân sách
                    self.db.scalar(
                        select(Campaign).where(Campaign.id == voucher.campaign_id).with_for_update()
                    )
                user_uses = self.db.scalar(
                    select(func.count())
                    .select_from(Redemption)
                    .where(
                        Redemption.voucher_id == voucher.id,
                        Redemption.user_id == req.user_id,
                        Redemption.status == "active",
                    )
                )

        ctx = Context(
            user_id=req.user_id,
            tour_id=req.tour_id,
            travelers=req.travelers,
            subtotal_vnd=req.subtotal_vnd,
            today=self.today,
            departure_date=req.departure_date,
            promo_code=code,
        )
        return best_offer(ctx, campaigns, voucher, user_uses)

    def quote(self, req: QuoteRequest) -> PromoQuote:
        out = self._evaluate(req)
        return PromoQuote(
            valid=out.valid,
            discount_vnd=out.discount_vnd,
            reason=out.reason,
            campaign_name=out.campaign.name if out.campaign else None,
        )

    def redeem(self, req: RedeemRequest, actor: str = "tourhub") -> RedeemResult:
        existing = self.db.scalar(
            select(Redemption).where(Redemption.idempotency_key == req.idempotency_key)
        )
        if existing:
            return RedeemResult(redemption_id=existing.id, discount_vnd=existing.discount_vnd)

        out = self._evaluate(req, lock=True)
        if not out.valid or out.campaign is None:
            self.db.rollback()
            raise PromoError(409, out.reason or "Không áp dụng được khuyến mãi")

        redemption = Redemption(
            id=str(uuid.uuid4()),
            campaign_id=out.campaign.id,
            voucher_id=out.voucher.id if out.voucher else None,
            booking_id=req.booking_id,
            user_id=req.user_id,
            discount_vnd=out.discount_vnd,
            status="active",
            idempotency_key=req.idempotency_key,
        )
        out.campaign.spent_vnd += out.discount_vnd
        if out.voucher:
            out.voucher.used_count += 1
        self.db.add(redemption)
        audit(
            self.db,
            actor,
            "redeem",
            "redemption",
            redemption.id,
            {
                "booking_id": req.booking_id,
                "campaign_id": out.campaign.id,
                "discount_vnd": out.discount_vnd,
                "code": req.promo_code,
            },
        )
        self.db.commit()
        return RedeemResult(redemption_id=redemption.id, discount_vnd=redemption.discount_vnd)

    def release(self, redemption_id: str, actor: str = "tourhub") -> None:
        redemption = self.db.scalar(
            select(Redemption).where(Redemption.id == redemption_id).with_for_update()
        )
        if redemption is None:
            raise PromoError(404, "Không tìm thấy lượt áp mã")
        if redemption.status == "released":
            return  # gọi lại nhiều lần vẫn an toàn
        campaign = self.db.scalar(
            select(Campaign).where(Campaign.id == redemption.campaign_id).with_for_update()
        )
        campaign.spent_vnd -= redemption.discount_vnd
        if redemption.voucher_id:
            voucher = self.db.get(Voucher, redemption.voucher_id)
            voucher.used_count -= 1
        redemption.status = "released"
        audit(
            self.db,
            actor,
            "release",
            "redemption",
            redemption.id,
            {"booking_id": redemption.booking_id, "discount_vnd": redemption.discount_vnd},
        )
        self.db.commit()
