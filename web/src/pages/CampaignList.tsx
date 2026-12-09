import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { campaignStatus, conditionText, discountText, formatDate, formatVnd, KIND_LABEL } from "../format";
import type { Campaign } from "../types";

export function BudgetBar({ c }: { c: Campaign }) {
  if (c.budget_vnd === null) return <span className="muted">Không giới hạn · đã chi {formatVnd(c.spent_vnd)}</span>;
  const pct = Math.min(100, Math.round((c.spent_vnd / c.budget_vnd) * 100));
  return (
    <div>
      <div className="bar">
        <div className={pct >= 90 ? "fill hot" : "fill"} style={{ width: `${pct}%` }} />
      </div>
      <small className="muted">
        {formatVnd(c.spent_vnd)} / {formatVnd(c.budget_vnd)} ({pct}%)
      </small>
    </div>
  );
}

export default function CampaignList() {
  const [campaigns, setCampaigns] = useState<Campaign[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Campaign[]>("/admin/campaigns")
      .then(setCampaigns)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <p className="error">{error}</p>;
  if (!campaigns) return <p className="muted">Đang tải...</p>;

  return (
    <>
      <div className="row between">
        <h1>Chiến dịch khuyến mãi</h1>
        <Link className="button" to="/new">
          + Tạo chiến dịch
        </Link>
      </div>
      {campaigns.length === 0 ? (
        <p className="muted">Chưa có chiến dịch nào. Bấm “Tạo chiến dịch” để bắt đầu.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Chiến dịch</th>
              <th>Ưu đãi</th>
              <th>Thời gian</th>
              <th>Ngân sách</th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          <tbody>
            {campaigns.map((c) => {
              const status = campaignStatus(c);
              return (
                <tr key={c.id}>
                  <td>
                    <Link to={`/campaigns/${c.id}`}>
                      <strong>{c.name}</strong>
                    </Link>
                    <div className="muted">
                      {KIND_LABEL[c.kind]} · {conditionText(c)}
                    </div>
                  </td>
                  <td>{discountText(c)}</td>
                  <td>
                    {formatDate(c.starts_on)} – {formatDate(c.ends_on)}
                  </td>
                  <td style={{ minWidth: 180 }}>
                    <BudgetBar c={c} />
                  </td>
                  <td>
                    <span className={`badge ${status.tone}`}>{status.label}</span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </>
  );
}
