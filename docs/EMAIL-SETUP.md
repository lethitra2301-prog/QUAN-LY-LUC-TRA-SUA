# Cấu hình gửi hóa đơn qua email

Hệ thống gửi PDF hóa đơn qua SMTP. Không lưu thông tin SMTP trong mã nguồn và
không commit file `.env`.

Thiết lập các biến môi trường sau trong Render hoặc môi trường chạy cục bộ:

| Biến | Bắt buộc | Mô tả |
|---|---|---|
| `SMTP_HOST` | Có | Máy chủ SMTP của nhà cung cấp email |
| `SMTP_PORT` | Có | Cổng SMTP, mặc định `587` |
| `SMTP_FROM` | Có | Địa chỉ gửi hiển thị trên email |
| `SMTP_USERNAME` | Không | Tên đăng nhập SMTP; cần đặt cùng mật khẩu |
| `SMTP_PASSWORD` | Không | Mật khẩu hoặc app password do nhà cung cấp cấp |
| `SMTP_USE_TLS` | Không | Dùng STARTTLS; mặc định `true` |

Chỉ gửi cho email đã lưu trong hồ sơ khách hàng. Nếu cấu hình sai hoặc SMTP
không khả dụng, trang hóa đơn hiển thị lỗi và máy chủ ghi lỗi kỹ thuật vào log.
Không dán mật khẩu hoặc app password vào chat hay commit.
