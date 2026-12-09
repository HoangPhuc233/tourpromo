import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import { discountText, formatDate, formatVnd, KIND_HELP, KIND_LABEL, todayIso } from "../format";
import type { Campaign, DiscountType, Kind } from "../types";

function addDays(iso: string, days: number) {
  const d = new Date(`${iso}T00:00:00`);
  d.setDate(d.getDate() + days);
  return d.toLocaleDateString("en-CA");
}

function MoneyHint({ value }: { value: string }) {
  const n = Number(value);
  return value && n > 0 ? <small className="muted">= {formatVnd(n)}</small> : null;
}

export default function CampaignForm() {
  const navigate = useNavigate();
  const today = todayIso();
  const [kind, setKind] = useState<Kind>("voucher");
  const [name, setName] = useState("");
  const [discountType, setDiscountType] = useState<DiscountType>("percent");
  const [value, setValue] = useState("10");
  const [cap, setCap] = useState("");
  const [startsOn, setStartsOn] = useState(today);
  const [endsOn, setEndsOn] = useState(addDays(today, 30));
  const [minTravelers, setMinTravelers] = useState("4");
  const [minDays, setMinDays] = useState("30");
  const [budget, setBudget] = useState("");
  const [onlySomeTours, setOnlySomeTours] = useState(false);
  const [tourIds, setTourIds] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const num = (s: string) => (s.trim() === "" ? null : Number(s));
  const preview = discountText({
    discount_type: discountType,
    discount_value: Number(value) || 0,
    max_discount_vnd: discountType === "percent" ? num(cap) : null,
  });
  const condition =
    kind === "early_bird"
      ? `khi đặt trước ít nhất ${minDays || 0} ngày`
      : kind === "group"
        ? `cho đơn từ ${minTravelers || 0} khách`
        : "khi khách nhập mã";

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const ids = onlySomeTours
        ? tourIds
            .split(/[,\s]+/)
            .filter(Boolean)
            .map(Number)
        : null;
      if (ids && (ids.length === 0 || ids.some((n) => !Number.isInteger(n) || n <= 0))) {
        throw new Error("Danh sách tour không hợp lệ, ví dụ: 1, 3, 5");
      }
      const created = await api<Campaign>("/admin/campaigns", {
        method: "POST",
        body: {
          name,
          kind,
          discount_type: discountType,
          discount_value: Number(value),
          max_discount_vnd: discountType === "percent" ? num(cap) : null,
          starts_on: startsOn,
          ends_on: endsOn,
          tour_ids: ids,
          min_travelers: kind === "group" ? Number(minTravelers) : 1,
          min_days_before: kind === "early_bird" ? Number(minDays) : 0,
          budget_vnd: num(budget),
        },
      });
      navigate(`/campaigns/${created.id}`, { state: { justCreated: true } });
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="narrow" onSubmit={submit}>
      <h1>Tạo chiến dịch</h1>

      <section className="card">
        <h2>1. Loại ưu đãi</h2>
        <div className="choices">
          {(Object.keys(KIND_LABEL) as Kind[]).map((k) => (
            <label key={k} className={k === kind ? "choice selected" : "choice"}>
              <input type="radio" name="kind" checked={k === kind} onChange={() => setKind(k)} />
              <strong>{KIND_LABEL[k]}</strong>
              <small className="muted">{KIND_HELP[k]}</small>
            </label>
          ))}
        </div>
        <label>
          Tên chiến dịch (khách sẽ thấy tên này)
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="VD: Hè rực rỡ giảm 10%" required />
        </label>
      </section>

      <section className="card">
        <h2>2. Mức giảm</h2>
        <div className="row">
          <label className="inline">
            <input type="radio" checked={discountType === "percent"} onChange={() => setDiscountType("percent")} /> Theo %
          </label>
          <label className="inline">
            <input type="radio" checked={discountType === "fixed"} onChange={() => setDiscountType("fixed")} /> Số tiền cố định
          </label>
        </div>
        <label>
          {discountType === "percent" ? "Giảm bao nhiêu %" : "Giảm bao nhiêu tiền (₫) mỗi đơn"}
          <input type="number" min={1} max={discountType === "percent" ? 100 : undefined} value={value} onChange={(e) => setValue(e.target.value)} required />
          {discountType === "fixed" && <MoneyHint value={value} />}
        </label>
        {discountType === "percent" && (
          <label>
            Giảm tối đa (₫, để trống nếu không giới hạn)
            <input type="number" min={1000} step={1000} value={cap} onChange={(e) => setCap(e.target.value)} />
            <MoneyHint value={cap} />
          </label>
        )}
        {kind === "early_bird" && (
          <label>
            Phải đặt trước ngày khởi hành ít nhất (ngày)
            <input type="number" min={1} value={minDays} onChange={(e) => setMinDays(e.target.value)} required />
          </label>
        )}
        {kind === "group" && (
          <label>
            Số khách tối thiểu trong một đơn
            <input type="number" min={2} value={minTravelers} onChange={(e) => setMinTravelers(e.target.value)} required />
          </label>
        )}
      </section>

      <section className="card">
        <h2>3. Thời gian, ngân sách, phạm vi</h2>
        <div className="row">
          <label>
            Bắt đầu
            <input type="date" value={startsOn} onChange={(e) => setStartsOn(e.target.value)} required />
          </label>
          <label>
            Kết thúc
            <input type="date" value={endsOn} min={startsOn} onChange={(e) => setEndsOn(e.target.value)} required />
          </label>
        </div>
        <label>
          Tổng ngân sách (₫, để trống nếu không giới hạn)
          <input type="number" min={1000} step={1000} value={budget} onChange={(e) => setBudget(e.target.value)} />
          <MoneyHint value={budget} />
          <small className="muted">Hết ngân sách thì chiến dịch tự ngừng, không lo chi vượt.</small>
        </label>
        <label className="inline">
          <input type="checkbox" checked={onlySomeTours} onChange={(e) => setOnlySomeTours(e.target.checked)} /> Chỉ áp dụng cho một số tour
        </label>
        {onlySomeTours && (
          <label>
            Số thứ tự tour (xem trong trang admin TourHub), cách nhau bởi dấu phẩy
            <input value={tourIds} onChange={(e) => setTourIds(e.target.value)} placeholder="VD: 1, 3" required />
          </label>
        )}
      </section>

      <p className="summary">
        Tóm tắt: <strong>{preview}</strong> {condition}, từ {formatDate(startsOn)} đến {formatDate(endsOn)}
        {budget ? `, ngân sách ${formatVnd(Number(budget))}` : ""}. Không cộng dồn với ưu đãi khác.
      </p>
      {error && <p className="error">{error}</p>}
      <button disabled={busy}>{busy ? "Đang lưu..." : "Lưu chiến dịch"}</button>
    </form>
  );
}
