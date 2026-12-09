import { useState, type FormEvent } from "react";
import { api } from "../api";
import { formatVnd, todayIso } from "../format";
import type { PromoQuote } from "../types";

export default function PreviewPage() {
  const [travelers, setTravelers] = useState("2");
  const [subtotal, setSubtotal] = useState("5000000");
  const [tourId, setTourId] = useState("1");
  const [departure, setDeparture] = useState(todayIso());
  const [code, setCode] = useState("");
  const [result, setResult] = useState<PromoQuote | null>(null);
  const [error, setError] = useState("");

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      setResult(
        await api<PromoQuote>("/admin/preview", {
          method: "POST",
          body: {
            user_id: 0, // khách giả định, chưa dùng mã nào
            tour_id: Number(tourId),
            departure_id: 0,
            travelers: Number(travelers),
            subtotal_vnd: Number(subtotal),
            departure_date: departure,
            promo_code: code.trim() || null,
          },
        }),
      );
    } catch (err) {
      setError((err as Error).message);
    }
  };

  const total = result ? Number(subtotal) - result.discount_vnd : 0;

  return (
    <div className="narrow">
      <h1>Thử giá</h1>
      <p className="muted">Nhập một đơn giả định để xem khách sẽ được giảm bao nhiêu với các chiến dịch đang chạy.</p>
      <form className="card" onSubmit={submit}>
        <div className="row">
          <label>
            Số khách
            <input type="number" min={1} value={travelers} onChange={(e) => setTravelers(e.target.value)} required />
          </label>
          <label>
            Tạm tính (₫)
            <input type="number" min={0} step={1000} value={subtotal} onChange={(e) => setSubtotal(e.target.value)} required />
          </label>
        </div>
        <div className="row">
          <label>
            Tour số
            <input type="number" min={1} value={tourId} onChange={(e) => setTourId(e.target.value)} required />
          </label>
          <label>
            Ngày khởi hành
            <input type="date" value={departure} onChange={(e) => setDeparture(e.target.value)} required />
          </label>
          <label>
            Mã giảm giá
            <input value={code} onChange={(e) => setCode(e.target.value.toUpperCase())} placeholder="(không bắt buộc)" />
          </label>
        </div>
        <button>Tính thử</button>
      </form>
      {error && <p className="error">{error}</p>}
      {result && (
        <section className="card">
          {result.valid ? (
            <>
              <p>
                Áp dụng: <strong>{result.campaign_name}</strong>
              </p>
              <dl className="price">
                <dt>Tạm tính</dt>
                <dd>{formatVnd(Number(subtotal))}</dd>
                <dt>Giảm</dt>
                <dd>-{formatVnd(result.discount_vnd)}</dd>
                <dt>Khách trả</dt>
                <dd className="total">{formatVnd(total)}</dd>
              </dl>
              {result.reason && <p className="warn">{result.reason}</p>}
            </>
          ) : (
            <p className="warn">Không giảm: {result.reason}</p>
          )}
        </section>
      )}
    </div>
  );
}
