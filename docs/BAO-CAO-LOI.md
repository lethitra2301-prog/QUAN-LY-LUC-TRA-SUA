# BÁO CÁO LỖI – QUẢN LÝ LỤC TRÀ SỮA

## 1. Mục đích

Ghi nhận, phân loại và theo dõi các vấn đề phát hiện trong quá trình kiểm thử phần mềm. Báo cáo được thực hiện bởi thành viên 6.

## 2. Danh sách lỗi

| Mã lỗi | Chức năng | Mô tả | Mức độ | Trạng thái |
|---|---|---|---|---|
| BUG001 | Quản lý sản phẩm | 5 test case thất bại do lỗi endpoint, hàm xử lý form không trả về response hợp lệ và yêu cầu xóa sản phẩm trả về HTTP 404. | Cao | Chờ xác minh và xử lý |
| BUG002 | Quản lý kho | Lỗi BuildError do template gọi endpoint products.index trong môi trường kiểm thử ở lần chạy trước. Lỗi không còn xuất hiện trong lần kiểm thử mới nhất. | Trung bình | Chờ xác nhận |
| BUG003 | Đăng ký tài khoản | 5 test case thất bại do ứng dụng không tìm thấy template register.html khi hiển thị trang đăng ký. | Cao | Chờ xác minh và xử lý |

## 3. Chi tiết lỗi

### BUG001 – Lỗi trong chức năng quản lý sản phẩm

- **Mã lỗi:** BUG001
- **Chức năng:** Quản lý sản phẩm.
- **Bước phát hiện:** Chạy kiểm thử tự động bằng Pytest.
- **Kết quả thực tế:** Có 5 test case thất bại. Các lỗi gồm BuildError khi tạo URL endpoint, hàm xử lý form không trả về response hợp lệ và yêu cầu xóa sản phẩm trả về HTTP 404.
- **Nguyên nhân sơ bộ:** Các endpoint hoặc chức năng xử lý sản phẩm trong môi trường kiểm thử chưa đáp ứng yêu cầu của các test case.
- **Mức độ:** Cao.
- **Trạng thái:** Chờ xác minh và xử lý.

### BUG002 – Lỗi endpoint khi hiển thị trang quản lý kho

- **Mã lỗi:** BUG002
- **Chức năng:** Quản lý kho.
- **Bước phát hiện:** Chạy kiểm thử trang quản lý kho sau khi đăng nhập.
- **Kết quả thực tế:** Lần kiểm thử trước thất bại với lỗi BuildError do template base.html gọi url_for('products.index') nhưng endpoint chưa được đăng ký trong ứng dụng kiểm thử.
- **Kết quả kiểm thử mới nhất:** Không còn test quản lý kho nào thất bại trong lần chạy toàn bộ bộ kiểm thử.
- **Mức độ:** Trung bình.
- **Trạng thái:** Chờ xác nhận.

### BUG003 – Thiếu template trang đăng ký tài khoản

- **Mã lỗi:** BUG003
- **Chức năng:** Đăng ký tài khoản.
- **Bước phát hiện:** Chạy kiểm thử tự động bằng Pytest.
- **Kết quả thực tế:** 5 test case thất bại với lỗi TemplateNotFound: register.html khi ứng dụng cần hiển thị trang đăng ký.
- **Nguyên nhân sơ bộ:** Chưa có template register.html trong thư mục templates tại thời điểm kiểm thử.
- **Mức độ:** Cao.
- **Trạng thái:** Chờ xác minh và xử lý.
### BUG004 – Xử lý dữ liệu sản phẩm không đúng cấu trúc

- **Mã lỗi:** BUG004
- **Chức năng:** Tính tổng tiền đơn hàng.
- **Bước phát hiện:** Kiểm thử bổ sung hàm `calculate_order_total` với dữ liệu sai cấu trúc.
- **Dữ liệu kiểm thử:** `[None]`, `[123]`.
- **Kết quả thực tế:** Hàm phát sinh `TypeError` với thông báo dữ liệu không thể kiểm tra bằng toán tử `in`.
- **Kết quả mong đợi:** Hàm cần kiểm tra kiểu dữ liệu của từng phần tử trước khi truy cập thông tin giá và số lượng, đồng thời trả về lỗi dữ liệu không hợp lệ.
- **Nguyên nhân sơ bộ:** Hàm chưa kiểm tra kiểu dữ liệu của từng phần tử trong danh sách sản phẩm.
- **Mức độ:** Trung bình.
- **Trạng thái:** Chờ xác minh và xử lý.

## 4. Tổng hợp kết quả

- Tổng số test case: 49.
- Số test Passed: 39.
- Số test Failed: 10.
- Tỷ lệ Passed: 79,59%.
- Số nhóm vấn đề được ghi nhận: 3.
- Các test đăng nhập, đăng xuất và các nhóm kiểm thử còn lại ngoài đăng ký, sản phẩm đều đạt trong lần chạy mới nhất.

Lưu ý: BUG001 và BUG003 vẫn còn xuất hiện trong kết quả kiểm thử mới nhất. BUG002 không còn tái xuất hiện nhưng cần xác nhận trước khi đóng lỗi.

## 5. Quy trình xử lý lỗi

1. Thành viên 6 thực hiện kiểm thử và ghi nhận lỗi.
2. Thông báo lỗi cho thành viên phụ trách chức năng.
3. Thành viên phụ trách kiểm tra và xử lý phần code của mình.
4. Thành viên 6 chạy lại các test case liên quan.
5. Cập nhật trạng thái lỗi dựa trên kết quả kiểm thử lại.

## 6. Quy ước trạng thái

- **Chờ xác minh và xử lý:** Đã ghi nhận vấn đề, chờ kiểm tra nguyên nhân.
- **Đang xử lý:** Thành viên phụ trách đang khắc phục.
- **Đã sửa:** Thành viên phụ trách thông báo đã sửa.
- **Đã kiểm tra lại:** Thành viên 6 đã chạy kiểm thử và xác nhận kết quả.

**Người lập báo cáo:** Thành viên 6

**Ngày ghi nhận:** 20/12/2026
