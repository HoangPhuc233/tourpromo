"""Test từng luật của bộ luật giảm giá (không cần database)."""

from datetime import date, timedelta

from app.models import Campaign, Voucher
from app.services.rules import Context, best_offer, campaign_rejection, discount_for

TODAY = date(2027, 1, 10)


def campaign(**kw) -> Campaign:
    base = dict(
        id=1,
        name="C",
        kind="group",
        discount_type="percent",
        discount_value=10,
        max_discount_vnd=None,
        starts_on=TODAY - timedelta(days=5),
        ends_on=TODAY + timedelta(days=30),
        tour_ids=None,
        min_travelers=1,
        min_days_before=0,
        budget_vnd=None,
        spent_vnd=0,
        is_active=True,
    )
    base.update(kw)
    return Campaign(**base)


def ctx(**kw) -> Context:
    base = dict(
        user_id=1,
        tour_id=7,
        travelers=2,
        subtotal_vnd=4_000_000,
        today=TODAY,
        departure_date=TODAY + timedelta(days=40),
    )
    base.update(kw)
    return Context(**base)


# ---- cách tính tiền ----
def test_percent_discount():
    assert discount_for(campaign(discount_value=10), 4_000_000) == 400_000


def test_percent_discount_capped():
    assert discount_for(campaign(discount_value=50, max_discount_vnd=300_000), 4_000_000) == 300_000


def test_fixed_discount_never_exceeds_subtotal():
    assert (
        discount_for(campaign(discount_type="fixed", discount_value=9_000_000), 4_000_000)
        == 4_000_000
    )


def test_discount_limited_by_remaining_budget():
    c = campaign(budget_vnd=1_000_000, spent_vnd=900_000)
    assert discount_for(c, 4_000_000) == 100_000


# ---- điều kiện chiến dịch ----
def test_inactive_campaign_rejected():
    assert campaign_rejection(campaign(is_active=False), ctx()) == "Chương trình đã tạm dừng"


def test_campaign_not_started_or_ended():
    assert "bắt đầu" in campaign_rejection(campaign(starts_on=TODAY + timedelta(days=1)), ctx())
    assert (
        campaign_rejection(campaign(ends_on=TODAY - timedelta(days=1)), ctx())
        == "Chương trình đã kết thúc"
    )


def test_tour_scope():
    assert campaign_rejection(campaign(tour_ids=[7, 8]), ctx(tour_id=7)) is None
    assert (
        campaign_rejection(campaign(tour_ids=[8]), ctx(tour_id=7)) == "Không áp dụng cho tour này"
    )


def test_group_needs_min_travelers():
    c = campaign(min_travelers=4)
    assert campaign_rejection(c, ctx(travelers=3)) == "Cần ít nhất 4 khách"
    assert campaign_rejection(c, ctx(travelers=4)) is None


def test_early_bird_needs_enough_days_before():
    c = campaign(kind="early_bird", min_days_before=30)
    assert campaign_rejection(c, ctx(departure_date=TODAY + timedelta(days=30))) is None
    assert "30 ngày" in campaign_rejection(c, ctx(departure_date=TODAY + timedelta(days=29)))
    assert campaign_rejection(c, ctx(departure_date=None)) == "Thiếu ngày khởi hành"


def test_budget_exhausted():
    c = campaign(budget_vnd=1_000_000, spent_vnd=1_000_000)
    assert campaign_rejection(c, ctx()) == "Chương trình đã hết ngân sách"


# ---- voucher ----
def voucher(c: Campaign, **kw) -> Voucher:
    v = Voucher(
        id=1, code="SALE10", campaign_id=c.id, max_uses=None, used_count=0, per_user_limit=1
    )
    for k, val in kw.items():
        setattr(v, k, val)
    v.campaign = c
    return v


def test_unknown_code():
    out = best_offer(ctx(promo_code="NOPE"), [], None)
    assert not out.valid and out.reason == "Mã không tồn tại"


def test_voucher_applies():
    v = voucher(campaign(kind="voucher", discount_value=10))
    out = best_offer(ctx(promo_code="SALE10"), [], v)
    assert out.valid and out.discount_vnd == 400_000 and out.voucher is v


def test_voucher_usage_limit():
    v = voucher(campaign(kind="voucher"), max_uses=5, used_count=5)
    assert best_offer(ctx(promo_code="SALE10"), [], v).reason == "Mã đã hết lượt sử dụng"


def test_voucher_per_user_limit():
    v = voucher(campaign(kind="voucher"), per_user_limit=1)
    out = best_offer(ctx(promo_code="SALE10"), [], v, user_voucher_uses=1)
    assert out.reason == "Bạn đã dùng hết lượt của mã này"


def test_voucher_campaign_not_offered_automatically():
    out = best_offer(ctx(), [campaign(kind="voucher")])
    assert not out.valid


# ---- không cộng dồn ----
def test_no_stacking_picks_best_single_offer():
    small = campaign(id=1, name="Nhóm", discount_type="fixed", discount_value=200_000)
    big = campaign(id=2, name="Đặt sớm", kind="early_bird", discount_value=15)
    v = voucher(campaign(id=3, kind="voucher", discount_value=10))
    out = best_offer(ctx(promo_code="SALE10"), [small, big], v)
    assert out.discount_vnd == 600_000  # 15% của 4tr, không phải 200k + 600k + 400k
    assert out.campaign is big


def test_bad_code_still_gets_auto_offer_with_reason():
    auto = campaign(discount_type="fixed", discount_value=100_000)
    out = best_offer(ctx(promo_code="NOPE"), [auto], None)
    assert out.valid and out.discount_vnd == 100_000
    assert out.reason.startswith("Mã không tồn tại")


def test_no_offer_without_code():
    out = best_offer(ctx(), [])
    assert not out.valid and out.reason == "Không có khuyến mãi phù hợp"
