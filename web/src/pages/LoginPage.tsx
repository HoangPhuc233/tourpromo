import { useState, type FormEvent } from "react";
import { api, staffStore, type Staff } from "../api";

export default function LoginPage({ onLogin }: { onLogin: (s: Staff) => void }) {
  const [name, setName] = useState("");
  const [key, setKey] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    const staff = { name: name.trim(), key };
    setBusy(true);
    setError("");
    try {
      await api("/admin/campaigns", { staff }); // kiểm tra khoá
      staffStore.set(staff);
      onLogin(staff);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="card form" onSubmit={submit}>
      <h1>TourPromo</h1>
      <p className="muted">Trang quản lý khuyến mãi cho nhân viên.</p>
      <label>
        Tên của bạn (ghi vào nhật ký thay đổi)
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="VD: Lan – Marketing" required />
      </label>
      <label>
        Khoá truy cập
        <input type="password" value={key} onChange={(e) => setKey(e.target.value)} required />
      </label>
      {error && <p className="error">{error}</p>}
      <button disabled={busy}>{busy ? "Đang kiểm tra..." : "Vào trang quản lý"}</button>
    </form>
  );
}
