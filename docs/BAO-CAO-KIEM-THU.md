# BÁO CÁO KIỂM THỬ – QUẢN LÝ LỤC TRÀ SỮA

## 1. Thông tin chung

- Tên dự án: Phần mềm quản lý Lục Trà Sữa
- Người thực hiện: Thành viên 6
- Công cụ kiểm thử tự động: Pytest
- Phương pháp kiểm thử: Kiểm thử chức năng và kiểm thử tự động
- Môi trường kiểm thử: Python và môi trường chạy dự án

## 2. Mục tiêu kiểm thử

- Kiểm tra các chức năng của phần mềm có hoạt động đúng yêu cầu hay không.
- Phát hiện lỗi trong quá trình sử dụng.
- Kiểm tra tính chính xác của dữ liệu đầu vào và đầu ra.
- Ghi nhận kết quả và đề xuất hướng khắc phục lỗi.

## 3. Phạm vi kiểm thử

- Đăng nhập và đăng xuất.
- Quản lý sản phẩm.
- Quản lý khách hàng.
- Quản lý bán hàng.
- Quản lý hóa đơn.
- Quản lý kho và báo cáo.

## 4. Danh sách chức năng kiểm thử

| STT | Chức năng | Nội dung kiểm thử | Trạng thái |
|---|---|---|---|
| 1 | Đăng nhập | Kiểm tra tài khoản và mật khẩu | Chưa kiểm thử |
| 2 | Sản phẩm | Thêm, sửa, xóa, tìm kiếm | Chưa kiểm thử |
| 3 | Khách hàng | Thêm, sửa, xóa, tìm kiếm | Chưa kiểm thử |
| 4 | Bán hàng | Tạo đơn hàng, tính tổng tiền | Chưa kiểm thử |
| 5 | Hóa đơn | Kiểm tra thông tin và tổng tiền | Chưa kiểm thử |
| 6 | Kho và báo cáo | Kiểm tra dữ liệu kho và doanh thu | Chưa kiểm thử |

## 5. Kết quả kiểm thử

Kết quả kiểm thử sẽ được cập nhật theo các trạng thái:

- PASS: Chức năng hoạt động đúng yêu cầu.
- FAIL: Chức năng hoạt động không đúng yêu cầu.
- BLOCKED: Chưa thể kiểm thử do thiếu điều kiện hoặc chức năng liên quan.
- NOT TESTED: Chưa thực hiện kiểm thử.

| Tổng số chức năng | PASS | FAIL | BLOCKED | NOT TESTED |
|---|---|---|---|---|
| 6 | 0 | 0 | 0 | 6 |

*Lưu ý: Các số liệu trên là trạng thái ban đầu, cần cập nhật sau khi kiểm thử thực tế.*

## 6. Đánh giá

Hiện tại, các chức năng đang trong quá trình chuẩn bị kiểm thử. Chưa có đủ kết quả thực tế để đánh giá mức độ hoàn thiện của phần mềm.

Sau khi tiến hành kiểm thử, thành viên 6 sẽ tổng hợp kết quả, ghi nhận lỗi phát hiện được và phối hợp với các thành viên liên quan để khắc phục.

## 7. Theo dõi và khắc phục lỗi

Các lỗi phát hiện trong quá trình kiểm thử sẽ được ghi nhận trong file `BAO-CAO-LOI.md`.

Thông tin theo dõi bao gồm:

- Mã lỗi.
- Tên chức năng xảy ra lỗi.
- Mô tả lỗi.
- Mức độ nghiêm trọng.
- Kết quả mong đợi.
- Kết quả thực tế.
- Trạng thái xử lý.

## 8. Minh chứng kiểm thử

Ảnh chụp giao diện và kết quả chạy kiểm thử sẽ được lưu trong thư mục `docs/screenshots/` để phục vụ việc đối chiếu và đánh giá.
