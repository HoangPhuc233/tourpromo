export type Kind = "early_bird" | "group" | "voucher";
export type DiscountType = "percent" | "fixed";

export interface Campaign {
  id: number;
  name: string;
  kind: Kind;
  discount_type: DiscountType;
  discount_value: number;
  max_discount_vnd: number | null;
  starts_on: string;
  ends_on: string;
  tour_ids: number[] | null;
  min_travelers: number;
  min_days_before: number;
  budget_vnd: number | null;
  spent_vnd: number;
  is_active: boolean;
}

export interface Voucher {
  id: number;
  code: string;
  campaign_id: number;
  max_uses: number | null;
  used_count: number;
  per_user_limit: number;
}

export interface PromoQuote {
  valid: boolean;
  discount_vnd: number;
  reason: string | null;
  campaign_name: string | null;
}

export interface AuditEntry {
  id: number;
  actor: string;
  action: string;
  entity: string;
  entity_id: string;
  data: Record<string, unknown>;
  created_at: string;
}
