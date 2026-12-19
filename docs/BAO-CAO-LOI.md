# BÁO CÁO LỖI – QUẢN LÝ LỤC TRÀ SỮA

## 1. Mục đích

Ghi nhận, phân loại và theo dõi các vấn đề phát hiện trong quá trình kiểm thử phần mềm. Báo cáo được thực hiện bởi thành viên 6.

## 2. Danh sách lỗi

| Mã lỗi | Chức năng | Mô tả | Mức độ | Trạng thái |
|---|---|---|---|---|
| BUG001 | Quản lý sản phẩm | Các đường dẫn kiểm thử sản phẩm trả về HTTP 404 do chưa có route xử lý tương ứng trong products.py. | Cao | Chờ thành viên phụ trách kiểm tra |
| BUG002 | Quản lý kho | Trang quản lý kho không hiển thị sau đăng nhập do template base.html gọi endpoint products.index chưa tồn tại. | Trung bình | Chờ thành viên phụ trách kiểm tra |

## 3. Chi tiết lỗi

### BUG001 – Các route quản lý sản phẩm chưa hoạt động

- **Mã lỗi:** BUG001
- **Chức năng:** Quản lý sản phẩm
- **Bước phát hiện:** Chạy kiểm thử tự động bằng Pytest.
- **Kết quả thực tế:** Các yêu cầu truy cập danh sách, tìm kiếm, thêm, sửa và xóa sản phẩm trả về HTTP 404.
- **Nguyên nhân sơ bộ:** File products.py hiện mới khai báo Blueprint, chưa có các route xử lý tương ứng.
- **Mức độ:** Cao.
- **Trạng thái:** Chờ thành viên phụ trách kiểm tra.

### BUG002 – Lỗi endpoint khi hiển thị trang quản lý kho

- **Mã lỗi:** BUG002
- **Chức năng:** Quản lý kho
- **Bước phát hiện:** Đăng nhập rồi truy cập trang /inventory/.
- **Kết quả thực tế:** Kiểm thử thất bại với lỗi BuildError.
- **Nguyên nhân sơ bộ:** Template base.html gọi url_for('products.index') nhưng endpoint này chưa tồn tại trong ứng dụng kiểm thử.
- **Mức độ:** Trung bình.
- **Trạng thái:** Chờ thành viên phụ trách kiểm tra.

## 4. Tổng hợp kết quả

- Tổng số test case: 32.
- Số test Passed: 24.
- Số test Failed: 8.
- Số lỗi được ghi nhận: 2 nhóm vấn đề.
- Các test đăng nhập, đăng xuất và tính tổng tiền đơn hàng đều đạt.

Lưu ý: BUG001 và BUG002 được ghi nhận dựa trên kết quả kiểm thử hiện tại. Cần kiểm tra lại sau khi các phần liên quan được hoàn thiện.

## 5. Quy trình xử lý lỗi

1. Thành viên 6 thực hiện kiểm thử và ghi nhận lỗi.
2. Thông báo lỗi cho thành viên phụ trách chức năng.
3. Thành viên phụ trách kiểm tra và xử lý phần code của mình.
4. Thành viên 6 chạy lại test case liên quan.
5. Cập nhật trạng thái lỗi dựa trên kết quả kiểm thử lại.

## 6. Quy ước trạng thái

- Chờ thành viên phụ trách kiểm tra: Đã ghi nhận vấn đề, chờ xác minh.
- Đang xử lý: Thành viên phụ trách đang khắc phục.
- Đã sửa: Thành viên phụ trách thông báo đã sửa.
- Đã kiểm tra lại: Thành viên 6 đã chạy kiểm thử và xác nhận kết quả.

**Người lập báo cáo:** Thành viên 6
**Ngày ghi nhận:** 19/12/2026
