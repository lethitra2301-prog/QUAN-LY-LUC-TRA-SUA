# member1_auth – Module Xác Thực & Phân Quyền

Tác giả: **Member 1 – Lê Thị Trà**  
Nhánh: `member1-auth-permission`

---

## Tổng quan

Module `member1_auth` chịu trách nhiệm toàn bộ luồng xác thực người dùng
(đăng nhập, đăng xuất) và phân quyền theo vai trò (`admin` / `staff`)
cho ứng dụng Quản Lý Quán Lục Trà Sữa.

---

## Cấu trúc module

```
member1_auth/
├── __init__.py          # Export auth_bp để app.py import gọn
├── routes.py            # Blueprint "member1_auth": /login, /logout
├── auth_service.py      # Xác thực mật khẩu, phân biệt loại lỗi
├── user_repository.py   # Truy vấn DB qua SQLAlchemy session của app
├── models.py            # Dataclass User (tách biệt với ORM models.py)
├── decorators.py        # @login_required, @admin_required, @staff_required
├── permissions.py       # has_role(), admin_required, staff_required thuần
├── database.py          # Engine lazy (không crash khi thiếu DATABASE_URL)
└── schema.sql           # Script tạo bảng [user] cho SQL Server
```

---

## Luồng đăng nhập

```
POST /login
  └─► routes.login()
        ├─► auth_service.authenticate_user()
        │     ├─► user_repository.get_user_by_username()   # SELECT từ [user]
        │     ├─► kiểm tra is_active  → AccountLockedError
        │     └─► kiểm tra password   → InvalidCredentialsError
        ├─► _establish_session()   # ghi user_id, username, full_name, role
        └─► redirect("/")
```

Lỗi hiển thị **inline** trên trang login (không redirect), giúp người dùng
biết ngay vấn đề mà không mất dữ liệu đã nhập.

---

## Phân quyền

| Decorator | Cho phép |
|---|---|
| `@login_required` | Mọi user đã đăng nhập |
| `@staff_required` | `admin` và `staff` |
| `@admin_required` | Chỉ `admin` |

Các decorator đặt trong `member1_auth/decorators.py`, dùng bởi blueprint
khác qua `from member1_auth.decorators import admin_required`.

`permissions.py` cung cấp hàm thuần `has_role(user, roles)` không phụ thuộc
Flask, dễ test độc lập.

---

## Session keys

| Key | Giá trị |
|---|---|
| `user_id` | `int` – ID trong bảng `[user]` |
| `username` | `str` |
| `full_name` | `str` |
| `role` | `"admin"` hoặc `"staff"` |
| `member1_username` | `str` – alias tương thích ngược |

---

## Khởi tạo database

```sql
-- Chạy schema.sql trong database được cấu hình ở DATABASE_URL
-- Sau đó sinh password hash:
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('Admin@123'))"
-- Rồi INSERT tài khoản admin theo hướng dẫn trong schema.sql
```

Hoặc dùng `init_db.py` để tạo bảng và seed dữ liệu mẫu tự động:

```bash
python init_db.py
# Tài khoản mặc định: admin / Admin@123
```

---

## Chạy test

```bash
# Chỉ test module member1
pytest tests/test_member1_auth.py -v

# Toàn bộ bộ test
pytest tests -v
```

Bộ test `test_member1_auth.py` phủ:
- `auth_service`: 7 case (thành công, sai mật khẩu, sai user, rỗng, khóa, trim)
- `permissions.has_role`: 5 case
- Routes HTTP: 10 case (login/logout đủ luồng)
- Decorators: 5 case (401, 403, 200 theo vai trò)

---

## Ghi chú kỹ thuật

- `user_repository.py` dùng `db.session` (SQLAlchemy session của app) thay vì
  engine riêng → tương thích cả SQLite (test) lẫn SQL Server (production).
- `database.py` giữ engine lazy để import module không crash khi chạy test
  mà không cần file `.env`.
- Blueprint đặt tên `"member1_auth"` để khớp với `url_for("member1_auth.login")`
  trong `templates/login.html` và `templates/base.html` do Member 6 phụ trách.
