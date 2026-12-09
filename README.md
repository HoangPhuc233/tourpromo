# TourPromo

**Demo: https://tourpromo.onrender.com** (trang nhân viên, cần khoá; gói miễn phí nên lần mở đầu chờ khoảng 1 phút)

Service quản lý khuyến mãi cho website đặt tour [TourHub](https://github.com/HoangPhuc233/tourhub).
Nhân viên tự tạo chiến dịch mà không cần sửa code hay database; TourHub gọi sang để báo giá và áp mã.

## Bộ luật (`app/services/rules.py`)
- **Đặt sớm** (`early_bird`): đặt trước ít nhất N ngày so với ngày khởi hành.
- **Nhóm** (`group`): từ N khách trở lên.
- **Voucher** (`voucher`): mã nhập tay, giới hạn tổng lượt dùng và lượt dùng mỗi người.
- Giảm theo % (có trần) hoặc số tiền cố định; giới hạn theo tour, theo thời gian, theo **ngân sách**.
- **Không cộng dồn**: mỗi đơn chỉ được chiến dịch giảm nhiều nhất.
- Mỗi luật có test riêng trong `tests/test_rules.py`.

## API
- Nội bộ (header `X-Internal-Key`, TourHub gọi):
  `POST /internal/quote`, `POST /internal/redeem` (idempotent), `POST /internal/redemptions/{id}/release`
- Nhân viên (header `X-Admin-Key`, `X-Actor` = tên người thao tác):
  `/admin/campaigns` (tạo, sửa, tạm dừng), `/admin/campaigns/{id}/vouchers`,
  `POST /admin/preview` (xem trước giá), `GET /admin/audit` (nhật ký ai đổi gì)
- Áp mã và trả mã khoá dòng chiến dịch (`SELECT ... FOR UPDATE`) để không vượt ngân sách khi nhiều đơn cùng lúc.

## Giao diện cho nhân viên (`web/`, React)
Nhân viên không cần biết kỹ thuật vẫn tự làm được:
- Xem các chiến dịch, trạng thái (đang chạy, tạm dừng, hết ngân sách) và thanh ngân sách đã chi.
- Tạo chiến dịch theo 3 bước, có câu tóm tắt ưu đãi trước khi lưu.
- Sửa nhanh mức giảm, ngày kết thúc, ngân sách; tạm dừng hoặc chạy lại.
- Tạo mã giảm giá, xem số lượt đã dùng.
- Thử giá với một đơn giả định; xem nhật ký ai đã đổi gì.

Đăng nhập bằng tên (ghi vào nhật ký) và khoá nhân viên (`ADMIN_API_KEY`).

Trên Windows: bấm đúp `mo-review.bat` để chạy API (cổng 8100) và giao diện (http://localhost:5174).

## Chạy thử
```bash
python -m venv .venv && .venv/Scripts/activate
pip install -r requirements-dev.txt
set DATABASE_URL=sqlite:///./dev.db
alembic upgrade head && python -m app.seed
uvicorn app.main:app --reload --port 8100      # http://localhost:8100/docs
pytest -q
```
Khoá mặc định khi phát triển nằm trong `app/config.py`; môi trường thật phải đặt biến môi trường riêng.

## Deploy
`Dockerfile` build giao diện và API vào một image (API ở `/api`, giao diện ở `/`).
Khi khởi động, container tự chạy migration và tạo dữ liệu mẫu (chỉ thêm nếu chưa có).

Biến môi trường khi deploy:
| Biến | Ý nghĩa |
|---|---|
| `ENVIRONMENT=production` | Bắt buộc khoá riêng; service không chạy nếu còn khoá mặc định |
| `DATABASE_URL` | Postgres (chấp nhận dạng `postgres://...`) |
| `INTERNAL_API_KEY` | Khoá TourHub dùng để gọi TourPromo |
| `ADMIN_API_KEY` | Khoá đăng nhập của nhân viên |
| `SENTRY_DSN` | Không bắt buộc. Có thì lỗi được gửi về Sentry và báo qua email |

Theo dõi: mỗi request ghi một dòng log JSON (có `request_id`, thời gian xử lý);
`/api/health` trả 503 khi mất kết nối database để nền tảng tự khởi động lại.
