from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CampaignBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    discount_type: Literal["percent", "fixed"]
    discount_value: int = Field(gt=0)
    max_discount_vnd: int | None = Field(default=None, gt=0)
    starts_on: date
    ends_on: date
    tour_ids: list[int] | None = None
    min_travelers: int = Field(default=1, ge=1, le=50)
    min_days_before: int = Field(default=0, ge=0, le=365)
    budget_vnd: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def check(self):
        if self.discount_type == "percent" and self.discount_value > 100:
            raise ValueError("Giảm theo % không được quá 100")
        if self.ends_on < self.starts_on:
            raise ValueError("Ngày kết thúc phải sau ngày bắt đầu")
        return self


class CampaignCreate(CampaignBase):
    kind: Literal["early_bird", "group", "voucher"]


class CampaignUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    discount_value: int | None = Field(default=None, gt=0)
    max_discount_vnd: int | None = Field(default=None, gt=0)
    ends_on: date | None = None
    budget_vnd: int | None = Field(default=None, gt=0)
    is_active: bool | None = None


class CampaignOut(CampaignCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    spent_vnd: int
    is_active: bool

    @model_validator(mode="after")
    def check(self):  # dữ liệu đã có trong DB thì không kiểm tra lại
        return self


class VoucherCreate(BaseModel):
    code: str = Field(pattern=r"^[A-Za-z0-9_-]{3,32}$")
    max_uses: int | None = Field(default=None, ge=1)
    per_user_limit: int = Field(default=1, ge=1)


class VoucherOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    campaign_id: int
    max_uses: int | None
    used_count: int
    per_user_limit: int


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor: str
    action: str
    entity: str
    entity_id: str
    data: dict
    created_at: datetime
