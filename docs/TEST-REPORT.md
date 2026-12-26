# TEST REPORT – QUẢN LÝ LỤC TRÀ SỮA

## 1. Thông tin chung

- **Tên dự án:** Phần mềm quản lý Lục Trà Sữa
- **Hạng mục:** Kiểm thử phần mềm
- **Người thực hiện:** Thành viên 6
- **Công cụ:** Python 3.13.14, Pytest 9.2.0
- **Ngày kiểm thử:** 26/12/2026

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
| Tổng số test case Passed | 205 |
| Failed | 0 |
| Tỷ lệ Passed | 100% |
| Warnings hiển thị | 0 |
| Subtests thành công | 3 |
| Thời gian chạy | 82,64 giây |

### 3.2. Các cảnh báo

Trong lần kiểm thử ngày 26/12/2026, kết quả chạy lệnh `python -m pytest -q` không hiển thị cảnh báo nào.

Các cảnh báo được ghi nhận ở lần kiểm thử trước chưa được xem là đã xử lý triệt để nếu chưa kiểm tra lại nguyên nhân trong mã nguồn.

## 4. Phân tích kết quả

- Toàn bộ 205 test case đều đạt.
- Không ghi nhận test case thất bại trong lần chạy này.
- Có 3 subtests thành công.
- Kết quả kiểm thử tự động phản ánh trạng thái của mã nguồn và môi trường kiểm thử tại thời điểm chạy; chưa thay thế cho việc kiểm thử nghiệm thu toàn bộ hệ thống.

## 5. Đánh giá

- Tỷ lệ Passed đạt 100%.
- Không có test case Failed.
- Bộ kiểm thử đã chạy thành công trên môi trường kiểm thử hiện tại.
- Cần tiếp tục kiểm thử trên môi trường triển khai thực tế trước khi nghiệm thu.

## 6. Kết luận và kiến nghị

Lần kiểm thử ngày 26/12/2026 ghi nhận 205 test case thành công, không có test case thất bại và có 3 subtests thành công. Thời gian thực hiện là 82,64 giây.

Thành viên 6 đã thực hiện kiểm thử tự động, tổng hợp kết quả và cập nhật báo cáo kiểm thử theo trạng thái mới nhất của dự án.

**Kiến nghị:**

- Tiếp tục theo dõi chất lượng mã nguồn.
- Kiểm thử lại trên môi trường triển khai thực tế.
- Duy trì cập nhật bộ test khi chức năng phần mềm thay đổi.
- Phối hợp với các thành viên phụ trách để kiểm tra lại khi có bản cập nhật mới.

**Người thực hiện: Thành viên 6**