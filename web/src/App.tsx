import { useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { staffStore, type Staff } from "./api";
import AuditPage from "./pages/AuditPage";
import CampaignDetail from "./pages/CampaignDetail";
import CampaignForm from "./pages/CampaignForm";
import CampaignList from "./pages/CampaignList";
import LoginPage from "./pages/LoginPage";
import PreviewPage from "./pages/PreviewPage";

export default function App() {
  const [staff, setStaff] = useState<Staff | null>(staffStore.get());

  if (!staff) return <LoginPage onLogin={setStaff} />;

  const logout = () => {
    staffStore.clear();
    setStaff(null);
  };

  return (
    <>
      <header className="topbar">
        <span className="brand">TourPromo</span>
        <nav>
          <NavLink to="/" end>
            Chiến dịch
          </NavLink>
          <NavLink to="/new">+ Tạo chiến dịch</NavLink>
          <NavLink to="/preview">Thử giá</NavLink>
          <NavLink to="/audit">Nhật ký</NavLink>
          <span className="muted">{staff.name}</span>
          <button className="link" onClick={logout}>
            Đăng xuất
          </button>
        </nav>
      </header>
      <main className="container">
        <Routes>
          <Route path="/" element={<CampaignList />} />
          <Route path="/new" element={<CampaignForm />} />
          <Route path="/campaigns/:id" element={<CampaignDetail />} />
          <Route path="/preview" element={<PreviewPage />} />
          <Route path="/audit" element={<AuditPage />} />
          <Route path="*" element={<p>Không tìm thấy trang.</p>} />
        </Routes>
      </main>
    </>
  );
}
