# Hướng dẫn phối hợp 6 thành viên – QUÁN LỤC TRÀ SỮA

## Quy ước chung
- Nhánh chính: `main`. Không commit trực tiếp lên `main`.
- Mỗi người tạo nhánh riêng, cập nhật `main` trước khi làm.
- Không sửa `.env`, `config.py`, `models.py` nếu chưa trao đổi với người 1.
- Không commit thư mục `.venv`, file `.env`, dữ liệu/mật khẩu thật.
- Mỗi tính năng phải chạy được trước khi tạo Pull Request.

## Phân công

| Thành viên | Nhiệm vụ | File chính | Nhánh gợi ý |
|---|---|---|---|
| 1 | Nền tảng, cấu hình, database, đăng nhập | `app.py`, `config.py`, `models.py`, `auth.py`, `utils.py`, `init_db.py` | `feature/core-auth` |
| 2 | Quản lý sản phẩm | `products.py`, `templates/products.html`, `templates/product_form.html` | `feature/products` |
| 3 | Khách hàng, nhân viên | `customers.py`, `employees.py`, các template tương ứng | `feature/customer-employee` |
| 4 | Đơn hàng, hóa đơn | `orders.py`, `templates/orders.html`, `templates/order_create.html`, `templates/order_detail.html` | `feature/orders` |
| 5 | Kho, nhập xuất, báo cáo | `inventory.py`, `reports.py`, các template tương ứng | `feature/inventory-reports` |
| 6 | Giao diện, kiểm thử, tài liệu | `static/css/style.css`, `tests/`, `docs/` | `feature/ui-testing-docs` |

## Git workflow cho từng người
```bash
git checkout main
git pull origin main
git checkout -b feature/ten-chuc-nang
# tạo/sửa file được giao và chạy thử
git add .
git commit -m "feat: implement assigned feature"
git push -u origin feature/ten-chuc-nang
```
Sau đó vào GitHub tạo Pull Request từ nhánh cá nhân vào `main`. Người 1 kiểm tra xung đột và chạy thử toàn hệ thống trước khi merge.

## Cách chạy
1. Tạo môi trường ảo và cài thư viện theo README.
2. Tạo database SQL Server tên `QuanLucTraSua`.
3. Sao chép `.env.example` thành `.env`, sửa `DATABASE_URL`.
4. Chạy `python init_db.py`, sau đó `python app.py`.
5. Mở `http://127.0.0.1:5000`.

## Kiểm thử
Chạy `pytest -v`. Bộ test dùng SQLite tạm thời, không đụng vào database SQL Server.
