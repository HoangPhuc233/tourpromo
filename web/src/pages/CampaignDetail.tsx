import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import { api } from "../api";
import { campaignStatus, conditionText, discountText, formatDate, KIND_LABEL } from "../format";
import type { Campaign, Voucher } from "../types";
import { BudgetBar } from "./CampaignList";

export default function CampaignDetail() {
  const { id } = useParams();
  const location = useLocation();
  const justCreated = (location.state as { justCreated?: boolean } | null)?.justCreated;
  const [campaign, setCampaign] = useState<Campaign | null>(null);
  const [vouchers, setVouchers] = useState<Voucher[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState(justCreated ? "Đã tạo chiến dịch." : "");

  const load = useCallback(async () => {
    try {
      const all = await api<Campaign[]>("/admin/campaigns");
      const c = all.find((x) => x.id === Number(id)) ?? null;
      setCampaign(c);
      if (c?.kind === "voucher") setVouchers(await api<Voucher[]>(`/admin/campaigns/${c.id}/vouchers`));
      if (!c) setError("Không tìm thấy chiến dịch");
    } catch (e) {
      setError((e as Error).message);
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  if (!campaign) return <p className={error ? "error" : "muted"}>{error || "Đang tải..."}</p>;

  const update = async (body: Record<string, unknown>, done: string) => {
    setError("");
    try {
      setCampaign(await api<Campaign>(`/admin/campaigns/${campaign.id}`, { method: "PATCH", body }));
      setNotice(done);
    } catch (e) {
      setError((e as Error).message);
    }
  };

  const status = campaignStatus(campaign);

  return (
    <>
      <Link to="/" className="muted">
        ← Tất cả chiến dịch
      </Link>
      <div className="row between">
        <h1>{campaign.name}</h1>
        <span className={`badge ${status.tone}`}>{status.label}</span>
      </div>
      {notice && <p className="success">{notice}</p>}
      {error && <p className="error">{error}</p>}

      <section className="card">
        <dl className="facts">
          <dt>Loại</dt>
          <dd>{KIND_LABEL[campaign.kind]}</dd>
          <dt>Ưu đãi</dt>
          <dd>{discountText(campaign)}</dd>
          <dt>Điều kiện</dt>
          <dd>{conditionText(campaign)}</dd>
          <dt>Thời gian</dt>
          <dd>
            {formatDate(campaign.starts_on)} – {formatDate(campaign.ends_on)}
          </dd>
          <dt>Ngân sách</dt>
          <dd>
            <BudgetBar c={campaign} />
          </dd>
        </dl>
        {campaign.is_active ? (
          <button className="secondary" onClick={() => update({ is_active: false }, "Đã tạm dừng chiến dịch.")}>
            Tạm dừng chiến dịch
          </button>
        ) : (
          <button onClick={() => update({ is_active: true }, "Đã chạy lại chiến dịch.")}>Chạy lại chiến dịch</button>
        )}
      </section>

      <EditForm campaign={campaign} onSave={update} />
      {campaign.kind === "voucher" && <Vouchers campaign={campaign} vouchers={vouchers} onChange={load} />}
    </>
  );
}

function EditForm({
  campaign,
  onSave,
}: {
  campaign: Campaign;
  onSave: (body: Record<string, unknown>, done: string) => Promise<void>;
}) {
  const [endsOn, setEndsOn] = useState(campaign.ends_on);
  const [budget, setBudget] = useState(campaign.budget_vnd?.toString() ?? "");
  const [value, setValue] = useState(campaign.discount_value.toString());

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const body: Record<string, unknown> = {};
    if (endsOn !== campaign.ends_on) body.ends_on = endsOn;
    if (Number(value) !== campaign.discount_value) body.discount_value = Number(value);
    if (budget && Number(budget) !== campaign.budget_vnd) body.budget_vnd = Number(budget);
    if (Object.keys(body).length === 0) return;
    onSave(body, "Đã lưu thay đổi.");
  };

  return (
    <form className="card" onSubmit={submit}>
      <h2>Sửa nhanh</h2>
      <div className="row">
        <label>
          {campaign.discount_type === "percent" ? "Mức giảm (%)" : "Mức giảm (₫)"}
          <input type="number" min={1} value={value} onChange={(e) => setValue(e.target.value)} />
        </label>
        <label>
          Kết thúc
          <input type="date" value={endsOn} min={campaign.starts_on} onChange={(e) => setEndsOn(e.target.value)} />
        </label>
        <label>
          Ngân sách (₫)
          <input type="number" min={campaign.spent_vnd} step={1000} value={budget} onChange={(e) => setBudget(e.target.value)} />
        </label>
      </div>
      <button>Lưu thay đổi</button>
    </form>
  );
}

function Vouchers({ campaign, vouchers, onChange }: { campaign: Campaign; vouchers: Voucher[]; onChange: () => void }) {
  const [code, setCode] = useState("");
  const [maxUses, setMaxUses] = useState("100");
  const [perUser, setPerUser] = useState("1");
  const [error, setError] = useState("");

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      await api(`/admin/campaigns/${campaign.id}/vouchers`, {
        method: "POST",
        body: { code, max_uses: maxUses ? Number(maxUses) : null, per_user_limit: Number(perUser) },
      });
      setCode("");
      onChange();
    } catch (err) {
      setError((err as Error).message);
    }
  };

  return (
    <section className="card">
      <h2>Mã giảm giá</h2>
      {vouchers.length === 0 ? (
        <p className="muted">Chưa có mã. Khách chỉ dùng được chiến dịch này khi có mã.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Mã</th>
              <th>Đã dùng</th>
              <th>Mỗi khách được dùng</th>
            </tr>
          </thead>
          <tbody>
            {vouchers.map((v) => (
              <tr key={v.id}>
                <td>
                  <code>{v.code}</code>
                </td>
                <td>
                  {v.used_count} / {v.max_uses ?? "không giới hạn"}
                </td>
                <td>{v.per_user_limit} lần</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <form className="row end" onSubmit={submit}>
        <label>
          Mã mới
          <input value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="VD: HE2027" required />
        </label>
        <label>
          Tổng lượt dùng
          <input type="number" min={1} value={maxUses} onChange={(e) => setMaxUses(e.target.value)} placeholder="Không giới hạn" />
        </label>
        <label>
          Mỗi khách
          <input type="number" min={1} value={perUser} onChange={(e) => setPerUser(e.target.value)} required />
        </label>
        <button>Tạo mã</button>
      </form>
      {error && <p className="error">{error}</p>}
    </section>
  );
}
