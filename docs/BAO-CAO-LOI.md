# BÁO CÁO LỖI – QUẢN LÝ LỤC TRÀ SỮA

## 1. Mục đích

Ghi nhận, phân loại và theo dõi các vấn đề phát hiện trong quá trình kiểm thử phần mềm. Báo cáo được thực hiện bởi thành viên 6.

## 2. Danh sách lỗi

| Mã lỗi | Chức năng | Mô tả | Mức độ | Trạng thái |
|---|---|---|---|---|
| BUG001 | Quản lý sản phẩm | Các lỗi endpoint và xử lý yêu cầu sản phẩm được ghi nhận ở lần kiểm thử trước, không tái xuất hiện trong lần kiểm thử toàn bộ mới nhất. | Cao | Chưa tái xuất hiện, cần theo dõi |
| BUG002 | Quản lý kho | Lỗi BuildError liên quan đến endpoint products.index được ghi nhận ở lần kiểm thử trước, không tái xuất hiện trong lần kiểm thử toàn bộ mới nhất. | Trung bình | Chưa tái xuất hiện, cần theo dõi |
| BUG003 | Đăng ký tài khoản | 5 test case chưa đạt, liên quan đến tải trang đăng ký và xử lý biểu mẫu đăng ký. | Cao | Chờ xác minh và xử lý |
| BUG004 | Đăng nhập, đăng xuất | 7 test case chưa đạt, liên quan đến xác thực tài khoản, đăng xuất và tải trang đăng nhập. | Cao | Chờ xác minh và xử lý |

## 3. Chi tiết lỗi

### BUG001 – Lỗi trong chức năng quản lý sản phẩm

- **Mã lỗi:** BUG001
- **Chức năng:** Quản lý sản phẩm.
- **Bước phát hiện:** Chạy kiểm thử tự động bằng Pytest ở lần kiểm thử trước.
- **Kết quả thực tế trước đây:** Có 5 test case thất bại, gồm lỗi BuildError khi tạo URL endpoint, hàm xử lý form không trả về response hợp lệ và yêu cầu xóa sản phẩm trả về HTTP 404.
- **Kết quả kiểm thử mới nhất:** Không ghi nhận test case thất bại thuộc nhóm quản lý sản phẩm trong lần chạy toàn bộ ngày 23/12/2026.
- **Trạng thái:** Chưa tái xuất hiện, cần theo dõi.

### BUG002 – Lỗi endpoint khi hiển thị trang quản lý kho

- **Mã lỗi:** BUG002
- **Chức năng:** Quản lý kho.
- **Bước phát hiện:** Chạy kiểm thử trang quản lý kho sau khi đăng nhập.
- **Kết quả thực tế trước đây:** Lỗi BuildError do template base.html gọi url_for('products.index') nhưng endpoint chưa được đăng ký trong ứng dụng kiểm thử.
- **Kết quả kiểm thử mới nhất:** Không ghi nhận test case thất bại thuộc nhóm quản lý kho trong lần chạy toàn bộ ngày 23/12/2026.
- **Trạng thái:** Chưa tái xuất hiện, cần theo dõi.

### BUG003 – Lỗi trong chức năng đăng ký tài khoản

- **Mã lỗi:** BUG003
- **Chức năng:** Đăng ký tài khoản.
- **Bước phát hiện:** Chạy kiểm thử tự động bằng Pytest.
- **Kết quả thực tế:** Có 5 test case chưa đạt, liên quan đến tải trang đăng ký, gửi biểu mẫu thiếu thông tin, xác nhận mật khẩu không khớp, mật khẩu không đáp ứng yêu cầu và tên tài khoản đã tồn tại.
- **Nguyên nhân cần xác minh:** Cần kiểm tra template đăng ký, route xử lý biểu mẫu, dữ liệu đầu vào và cơ chế kiểm tra tài khoản trùng lặp.
- **Mức độ:** Cao.
- **Trạng thái:** Chờ xác minh và xử lý.

### BUG004 – Các trường hợp kiểm thử đăng nhập và đăng xuất chưa đạt

- **Mã lỗi:** BUG004
- **Chức năng:** Đăng nhập và đăng xuất.
- **Bước phát hiện:** Chạy kiểm thử tự động bằng Pytest ngày 23/12/2026.
- **Kết quả thực tế:** Có 7 test case chưa đạt, liên quan đến:
  - Đăng nhập bằng mật khẩu không chính xác.
  - Đăng nhập bằng tên tài khoản không tồn tại.
  - Đăng nhập khi bỏ trống tên tài khoản.
  - Đăng nhập khi bỏ trống mật khẩu.
  - Đăng nhập bằng tài khoản không hoạt động.
  - Đăng xuất.
  - Kiểm tra khả năng tải trang đăng nhập.
- **Nguyên nhân cần xác minh:** Cần kiểm tra cấu hình ứng dụng, dữ liệu kiểm thử, quá trình xử lý xác thực và cơ chế quản lý phiên đăng nhập.
- **Mức độ:** Cao.
- **Trạng thái:** Chờ xác minh và xử lý.

## 4. Tổng hợp kết quả

Theo lần kiểm thử toàn bộ mới nhất ngày 23/12/2026:

- Tổng số test case: 65.
- Số test Passed: 53.
- Số test Failed: 12.
- Tỷ lệ Passed: 81,54%.
- Số warnings: 3.
- Số subtests thành công: 3.
- Số test thất bại thuộc nhóm đăng nhập, đăng xuất: 7.
- Số test thất bại thuộc nhóm đăng ký tài khoản: 5.

Các nhóm kiểm thử còn lại không ghi nhận test case thất bại trong lần chạy mới nhất.

Lưu ý: BUG001 và BUG002 là các vấn đề ghi nhận ở lần kiểm thử trước, chưa tái xuất hiện trong lần kiểm thử mới nhất. BUG003 và BUG004 vẫn cần được phối hợp xác minh và kiểm tra lại.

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
- **Chưa tái xuất hiện, cần theo dõi:** Lỗi không xuất hiện trong lần kiểm thử mới nhất nhưng chưa đủ căn cứ để kết luận đã được khắc phục hoàn toàn.

**Người lập báo cáo:** Thành viên 6

**Ngày cập nhật:** 23/12/2026
