"""Chiến dịch mẫu để thử. Chạy: python -m app.seed"""

from datetime import date, timedelta

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Campaign, Voucher
from app.services.promo import audit


def seed() -> None:
    today = date.today()
    with SessionLocal() as db:
        if db.scalar(select(Campaign)):
            print("Đã có dữ liệu, bỏ qua.")
            return
        early = Campaign(
            name="Đặt sớm 30 ngày giảm 10%",
            kind="early_bird",
            discount_type="percent",
            discount_value=10,
            max_discount_vnd=500_000,
            min_days_before=30,
            starts_on=today,
            ends_on=today + timedelta(days=180),
            spent_vnd=0,
        )
        group = Campaign(
            name="Nhóm từ 4 người giảm 400.000đ",
            kind="group",
            discount_type="fixed",
            discount_value=400_000,
            min_travelers=4,
            starts_on=today,
            ends_on=today + timedelta(days=180),
            spent_vnd=0,
        )
        voucher_campaign = Campaign(
            name="Mã SALE15 giảm 15%",
            kind="voucher",
            discount_type="percent",
            discount_value=15,
            max_discount_vnd=1_000_000,
            budget_vnd=20_000_000,
            starts_on=today,
            ends_on=today + timedelta(days=90),
            spent_vnd=0,
        )
        db.add_all([early, group, voucher_campaign])
        db.flush()
        db.add(
            Voucher(
                code="SALE15",
                campaign_id=voucher_campaign.id,
                max_uses=100,
                per_user_limit=1,
                used_count=0,
            )
        )
        for c in (early, group, voucher_campaign):
            audit(db, "seed", "create", "campaign", c.id, {"name": c.name})
        db.commit()
    print("Đã tạo 3 chiến dịch mẫu và mã SALE15.")


if __name__ == "__main__":
    seed()
