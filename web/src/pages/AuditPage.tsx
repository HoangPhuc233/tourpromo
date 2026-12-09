import { useEffect, useState } from "react";
import { api } from "../api";
import { formatDateTime, formatVnd } from "../format";
import type { AuditEntry } from "../types";

const ACTION: Record<string, string> = {
  create: "Tạo",
  update: "Sửa",
  redeem: "Áp mã cho đơn",
  release: "Trả mã (đơn huỷ)",
};
const ENTITY: Record<string, string> = { campaign: "chiến dịch", voucher: "mã", redemption: "" };
const FIELD: Record<string, string> = {
  is_active: "Trạng thái",
  ends_on: "Ngày kết thúc",
  budget_vnd: "Ngân sách",
  discount_value: "Mức giảm",
  max_discount_vnd: "Giảm tối đa",
  name: "Tên",
};

function show(field: string, value: string): string {
  if (field === "is_active") return value === "True" ? "đang chạy" : "tạm dừng";
  if (field.endsWith("_vnd") && /^\d+$/.test(value)) return formatVnd(Number(value));
  return value;
}

function describe(e: AuditEntry): string {
  const d = e.data as Record<string, any>;
  if (e.action === "redeem") return `Đơn #${d.booking_id}${d.code ? ` (mã ${d.code})` : ""}: giảm ${formatVnd(d.discount_vnd)}`;
  if (e.action === "release") return `Đơn #${d.booking_id}: hoàn ${formatVnd(d.discount_vnd)} vào ngân sách`;
  if (e.action === "update" && d.before)
    return Object.keys(d.after)
      .map((k) => `${FIELD[k] ?? k}: ${show(k, d.before[k])} → ${show(k, d.after[k])}`)
      .join(", ");
  return d.name ?? d.code ?? "";
}

export default function AuditPage() {
  const [entries, setEntries] = useState<AuditEntry[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<AuditEntry[]>("/admin/audit?limit=100")
      .then(setEntries)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!entries) return <p className="muted">Đang tải...</p>;

  return (
    <>
      <h1>Nhật ký thay đổi</h1>
      <p className="muted">Ai đã làm gì, lúc nào. Không ai sửa hay xoá được nhật ký này.</p>
      <table>
        <thead>
          <tr>
            <th>Thời gian</th>
            <th>Người làm</th>
            <th>Việc</th>
            <th>Chi tiết</th>
          </tr>
        </thead>
        <tbody>
          {entries.map((e) => (
            <tr key={e.id}>
              <td>{formatDateTime(e.created_at)}</td>
              <td>{e.actor}</td>
              <td>
                {ACTION[e.action] ?? e.action} {ENTITY[e.entity] ?? e.entity} {e.entity !== "redemption" && `#${e.entity_id}`}
              </td>
              <td>{describe(e)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
