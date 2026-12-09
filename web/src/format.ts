import type { Campaign, Kind } from "./types";

const vnd = new Intl.NumberFormat("vi-VN");
export const formatVnd = (n: number) => `${vnd.format(n)} ₫`;
export const formatDate = (iso: string) =>
  new Date(iso.length === 10 ? `${iso}T00:00:00` : iso).toLocaleDateString("vi-VN");
export const formatDateTime = (iso: string) => new Date(iso).toLocaleString("vi-VN");
export const todayIso = () => new Date().toLocaleDateString("en-CA");

export const KIND_LABEL: Record<Kind, string> = {
  early_bird: "Đặt sớm",
  group: "Đi nhóm",
  voucher: "Mã giảm giá",
};

export const KIND_HELP: Record<Kind, string> = {
  early_bird: "Tự động giảm cho khách đặt trước ngày khởi hành một số ngày.",
  group: "Tự động giảm cho đơn có từ một số khách trở lên.",
  voucher: "Khách nhập mã khi đặt tour. Tạo mã sau khi lưu chiến dịch.",
};

export function discountText(c: Pick<Campaign, "discount_type" | "discount_value" | "max_discount_vnd">) {
  if (c.discount_type === "fixed") return `Giảm ${formatVnd(c.discount_value)}`;
  const cap = c.max_discount_vnd ? ` (tối đa ${formatVnd(c.max_discount_vnd)})` : "";
  return `Giảm ${c.discount_value}%${cap}`;
}

export function conditionText(c: Campaign) {
  const parts: string[] = [];
  if (c.kind === "early_bird") parts.push(`đặt trước ≥ ${c.min_days_before} ngày`);
  if (c.min_travelers > 1) parts.push(`từ ${c.min_travelers} khách`);
  parts.push(c.tour_ids ? `tour số ${c.tour_ids.join(", ")}` : "mọi tour");
  return parts.join(" · ");
}

export type Status = { label: string; tone: "ok" | "muted" | "warn" | "bad" };

export function campaignStatus(c: Campaign): Status {
  const today = todayIso();
  if (!c.is_active) return { label: "Tạm dừng", tone: "muted" };
  if (today < c.starts_on) return { label: "Chưa bắt đầu", tone: "warn" };
  if (today > c.ends_on) return { label: "Đã kết thúc", tone: "muted" };
  if (c.budget_vnd !== null && c.spent_vnd >= c.budget_vnd) return { label: "Hết ngân sách", tone: "bad" };
  return { label: "Đang chạy", tone: "ok" };
}
