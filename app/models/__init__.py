"""Bảng của TourPromo. Tiền là số nguyên VND (BIGINT)."""

from datetime import date, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

CAMPAIGN_KINDS = ("early_bird", "group", "voucher")
DISCOUNT_TYPES = ("percent", "fixed")


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Campaign(Base):
    """Một chương trình khuyến mãi. Mỗi đơn chỉ được áp tối đa 1 chiến dịch (không cộng dồn)."""

    __tablename__ = "campaigns"
    __table_args__ = (
        CheckConstraint(f"kind IN {CAMPAIGN_KINDS}", name="kind"),
        CheckConstraint(f"discount_type IN {DISCOUNT_TYPES}", name="discount_type"),
        CheckConstraint("discount_value > 0", name="discount_positive"),
        CheckConstraint(
            "discount_type <> 'percent' OR discount_value <= 100", name="percent_max_100"
        ),
        CheckConstraint("ends_on >= starts_on", name="date_range"),
        CheckConstraint("budget_vnd IS NULL OR spent_vnd <= budget_vnd", name="within_budget"),
        CheckConstraint("spent_vnd >= 0", name="spent_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(20))
    discount_type: Mapped[str] = mapped_column(String(10))
    discount_value: Mapped[int] = mapped_column(BigInteger)  # % hoặc số VND
    max_discount_vnd: Mapped[int | None] = mapped_column(BigInteger)  # trần cho loại %
    starts_on: Mapped[date] = mapped_column(Date)
    ends_on: Mapped[date] = mapped_column(Date)
    tour_ids: Mapped[list[int] | None] = mapped_column(JSON)  # None = mọi tour
    min_travelers: Mapped[int] = mapped_column(Integer, default=1)
    min_days_before: Mapped[int] = mapped_column(Integer, default=0)  # cho early_bird
    budget_vnd: Mapped[int | None] = mapped_column(BigInteger)
    spent_vnd: Mapped[int] = mapped_column(BigInteger, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    vouchers: Mapped[list["Voucher"]] = relationship(back_populates="campaign")


class Voucher(Base):
    __tablename__ = "vouchers"
    __table_args__ = (
        CheckConstraint("used_count >= 0", name="used_non_negative"),
        CheckConstraint("max_uses IS NULL OR used_count <= max_uses", name="within_limit"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"), index=True)
    max_uses: Mapped[int | None] = mapped_column(Integer)
    used_count: Mapped[int] = mapped_column(Integer, default=0)
    per_user_limit: Mapped[int] = mapped_column(Integer, default=1)

    campaign: Mapped[Campaign] = relationship(back_populates="vouchers")


class Redemption(Base):
    """Một lần áp mã cho một đơn. Trả mã (release) thì đổi trạng thái, không xoá."""

    __tablename__ = "redemptions"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'released')", name="status"),
        UniqueConstraint("idempotency_key"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"), index=True)
    voucher_id: Mapped[int | None] = mapped_column(ForeignKey("vouchers.id"), index=True)
    booking_id: Mapped[int] = mapped_column(Integer, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True)
    discount_vnd: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[str] = mapped_column(String(10), default="active")
    idempotency_key: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    """Ai đã đổi gì: mọi thao tác tạo/sửa chiến dịch, voucher, áp/trả mã."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(40))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
