"""Bộ luật giảm giá. Hàm thuần, không đụng database, nên test được từng luật riêng.

Quy tắc chung:
- Mỗi đơn chỉ được 1 chiến dịch (không cộng dồn): chọn chiến dịch giảm nhiều nhất.
- Tiền giảm không vượt tạm tính, không vượt trần (max_discount_vnd), không vượt ngân sách còn lại.
"""

from dataclasses import dataclass
from datetime import date

from app.models import Campaign, Voucher


@dataclass(frozen=True)
class Context:
    user_id: int
    tour_id: int
    travelers: int
    subtotal_vnd: int
    today: date
    departure_date: date | None = None
    promo_code: str | None = None


@dataclass(frozen=True)
class Outcome:
    valid: bool
    discount_vnd: int = 0
    reason: str | None = None
    campaign: Campaign | None = None
    voucher: Voucher | None = None


def discount_for(campaign: Campaign, subtotal_vnd: int) -> int:
    if campaign.discount_type == "percent":
        amount = subtotal_vnd * campaign.discount_value // 100
        if campaign.max_discount_vnd is not None:
            amount = min(amount, campaign.max_discount_vnd)
    else:
        amount = campaign.discount_value
    if campaign.budget_vnd is not None:
        amount = min(amount, campaign.budget_vnd - campaign.spent_vnd)
    return max(0, min(amount, subtotal_vnd))


def campaign_rejection(campaign: Campaign, ctx: Context) -> str | None:
    """Trả lý do không áp được, hoặc None nếu đủ điều kiện."""
    if not campaign.is_active:
        return "Chương trình đã tạm dừng"
    if ctx.today < campaign.starts_on:
        return f"Chương trình bắt đầu từ {campaign.starts_on:%d/%m/%Y}"
    if ctx.today > campaign.ends_on:
        return "Chương trình đã kết thúc"
    if campaign.tour_ids is not None and ctx.tour_id not in campaign.tour_ids:
        return "Không áp dụng cho tour này"
    if ctx.travelers < campaign.min_travelers:
        return f"Cần ít nhất {campaign.min_travelers} khách"
    if campaign.kind == "early_bird":
        if ctx.departure_date is None:
            return "Thiếu ngày khởi hành"
        days = (ctx.departure_date - ctx.today).days
        if days < campaign.min_days_before:
            return f"Chỉ áp dụng khi đặt trước ít nhất {campaign.min_days_before} ngày"
    if campaign.budget_vnd is not None and campaign.spent_vnd >= campaign.budget_vnd:
        return "Chương trình đã hết ngân sách"
    return None


def voucher_rejection(voucher: Voucher, user_uses: int) -> str | None:
    if voucher.max_uses is not None and voucher.used_count >= voucher.max_uses:
        return "Mã đã hết lượt sử dụng"
    if user_uses >= voucher.per_user_limit:
        return "Bạn đã dùng hết lượt của mã này"
    return None


def best_offer(
    ctx: Context,
    auto_campaigns: list[Campaign],
    voucher: Voucher | None = None,
    user_voucher_uses: int = 0,
) -> Outcome:
    candidates: list[Outcome] = []
    code_reason: str | None = None

    for c in auto_campaigns:
        if c.kind != "voucher" and campaign_rejection(c, ctx) is None:
            amount = discount_for(c, ctx.subtotal_vnd)
            if amount > 0:
                candidates.append(Outcome(True, amount, None, c))

    if ctx.promo_code:
        if voucher is None:
            code_reason = "Mã không tồn tại"
        else:
            code_reason = campaign_rejection(voucher.campaign, ctx) or voucher_rejection(
                voucher, user_voucher_uses
            )
            if code_reason is None:
                amount = discount_for(voucher.campaign, ctx.subtotal_vnd)
                if amount > 0:
                    candidates.append(Outcome(True, amount, None, voucher.campaign, voucher))
                else:
                    code_reason = "Chương trình đã hết ngân sách"

    if not candidates:
        return Outcome(False, 0, code_reason or "Không có khuyến mãi phù hợp")

    best = max(candidates, key=lambda o: o.discount_vnd)
    # Có mã nhưng mã không hợp lệ: vẫn áp ưu đãi tự động, kèm lý do để khách biết.
    if code_reason and best.voucher is None:
        return Outcome(
            True, best.discount_vnd, f"{code_reason}; đã áp ưu đãi tốt nhất khác", best.campaign
        )
    return best
