# TEST REPORT – QUẢN LÝ LỤC TRÀ SỮA

## 1. Thông tin chung

- **Tên dự án:** Phần mềm quản lý Lục Trà Sữa
- **Hạng mục:** Kiểm thử phần mềm
- **Người thực hiện:** Thành viên 6
- **Công cụ:** Python 3.13.14, Pytest 9.2.0
- **Ngày kiểm thử:** 24/12/2026

## 2. Mục tiêu và phạm vi kiểm thử

Thực hiện kiểm thử tự động nhằm đánh giá hoạt động của các chức năng trong hệ thống, bao gồm:

- Đăng nhập và đăng xuất.
- Đăng ký tài khoản.
- Quản lý sản phẩm.
- Quản lý kho nguyên liệu.
- Tính tổng tiền đơn hàng.
- Các chức năng liên quan được xây dựng trong bộ kiểm thử.

## 3. Kết quả kiểm thử

**Lệnh thực hiện:**

```bash
python -m pytest -q
```

### 3.1. Tổng hợp kết quả

| Nội dung | Kết quả |
|---|---:|
| Tổng số test case | 141 |
| Passed | 141 |
| Failed | 0 |
| Tỷ lệ Passed | 100% |
| Warnings | 18 |
| Subtests thành công | 3 |
| Thời gian chạy | 50,48 giây |

### 3.2. Các cảnh báo

Quá trình kiểm thử ghi nhận 18 warnings, gồm:

- 16 cảnh báo `LegacyAPIWarning` liên quan đến việc sử dụng `Query.get()` đã bị đánh dấu lỗi thời trong SQLAlchemy 2.0.
- 2 cảnh báo `DeprecationWarning` liên quan đến `datetime.utcnow()` tại `invoices.py:321`.

Các cảnh báo trên không làm test case thất bại. Cần được thành viên phụ trách các phần mã nguồn liên quan xem xét trong quá trình bảo trì.

## 4. Phân tích kết quả

- Toàn bộ 141 test case đều đạt.
- Không ghi nhận test case thất bại trong lần chạy này.
- Các lỗi từng được ghi nhận ở những lần kiểm thử trước hiện không tái hiện trong bộ kiểm thử ngày 24/12/2026.
- Kết quả kiểm thử tự động phản ánh trạng thái của mã nguồn và môi trường kiểm thử tại thời điểm chạy; chưa thay thế cho việc kiểm thử nghiệm thu toàn bộ hệ thống.

## 5. Đánh giá

- Tỷ lệ Passed đạt 100%.
- Không có test case Failed.
- Còn 18 warnings cần được xem xét và xử lý phù hợp.
- Bộ kiểm thử đã chạy thành công, tuy nhiên cần tiếp tục kiểm thử trên môi trường triển khai thực tế trước khi nghiệm thu.

## 6. Kết luận và kiến nghị

Lần kiểm thử ngày 24/12/2026 ghi nhận 141/141 test case thành công, tương ứng tỷ lệ Passed 100%. Quá trình chạy có 18 warnings và 3 subtests thành công.

Thành viên 6 đã thực hiện kiểm thử tự động, tổng hợp kết quả và ghi nhận các cảnh báo cần theo dõi.

**Kiến nghị:**

- Tiếp tục theo dõi và xử lý các warnings.
- Kiểm thử lại trên môi trường triển khai thực tế.
- Duy trì cập nhật bộ test khi chức năng phần mềm thay đổi.
- Phối hợp với các thành viên phụ trách để kiểm tra lại khi có bản cập nhật mới.

**Người thực hiện: Thành viên 6**