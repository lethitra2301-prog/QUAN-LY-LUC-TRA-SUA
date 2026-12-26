# BÁO CÁO LỖI – QUẢN LÝ LỤC TRÀ SỮA

## 1. Mục đích

Ghi nhận, phân loại và theo dõi các vấn đề phát hiện trong quá trình kiểm thử phần mềm. Báo cáo được thực hiện bởi thành viên 6.

## 2. Danh sách lỗi đã ghi nhận

| Mã lỗi | Chức năng | Mô tả | Mức độ | Trạng thái |
|---|---|---|---|---|
| BUG001 | Quản lý sản phẩm | Từng ghi nhận lỗi endpoint, xử lý form và yêu cầu xóa sản phẩm trả về HTTP 404. | Cao | Chưa tái hiện trong lần kiểm thử 26/12/2026 |
| BUG002 | Quản lý kho | Từng ghi nhận lỗi BuildError do thiếu endpoint products.index trong môi trường kiểm thử. | Trung bình | Chưa tái hiện trong lần kiểm thử 26/12/2026 |
| BUG003 | Đăng ký tài khoản | Từng ghi nhận lỗi TemplateNotFound: register.html khi hiển thị trang đăng ký. | Cao | Chưa tái hiện trong lần kiểm thử 26/12/2026 |

## 3. Kết quả kiểm thử lại

Ngày 26/12/2026, thành viên 6 thực hiện chạy toàn bộ bộ kiểm thử bằng Pytest.

Kết quả:

- Tổng số test case Passed: 205.
- Failed: 0.
- Tỷ lệ Passed: 100%.
- Warnings hiển thị: 0.
- Subtests thành công: 3.
- Thời gian chạy: 82,64 giây.

Các vấn đề BUG001, BUG002 và BUG003 không tái hiện trong lần chạy kiểm thử này.

Lưu ý: Kết quả kiểm thử tự động chưa đủ căn cứ để khẳng định nguyên nhân lỗi đã được xử lý triệt để hoặc chức năng đã được nghiệm thu trên môi trường thực tế. Cần phối hợp với thành viên phụ trách để xác nhận trước khi đóng các lỗi.

## 4. Các cảnh báo cần theo dõi

Trong lần kiểm thử ngày 26/12/2026, kết quả chạy lệnh `python -m pytest -q` không hiển thị cảnh báo.

Các cảnh báo từng được ghi nhận ở lần kiểm thử trước gồm:

- 16 LegacyAPIWarning liên quan đến việc sử dụng Query.get() trong SQLAlchemy 2.0.
- 2 DeprecationWarning liên quan đến datetime.utcnow() tại invoices.py:321.

Chưa có đủ căn cứ để kết luận các cảnh báo cũ đã được xử lý triệt để. Thành viên phụ trách mã nguồn liên quan cần xem xét trong quá trình bảo trì.

## 5. Quy trình xử lý lỗi

1. Thành viên 6 thực hiện kiểm thử và ghi nhận lỗi.
2. Thông báo lỗi cho thành viên phụ trách chức năng.
3. Thành viên phụ trách kiểm tra và xử lý phần code của mình.
4. Thành viên 6 chạy lại các test case liên quan.
5. Cập nhật trạng thái lỗi dựa trên kết quả kiểm thử lại và xác nhận của thành viên phụ trách.

## 6. Quy ước trạng thái

- **Chờ xác minh và xử lý:** Đã ghi nhận vấn đề, chờ kiểm tra nguyên nhân.
- **Đang xử lý:** Thành viên phụ trách đang khắc phục.
- **Chưa tái hiện:** Lỗi không xuất hiện trong lần kiểm thử mới nhất.
- **Đã sửa:** Thành viên phụ trách xác nhận đã sửa.
- **Đã kiểm tra lại:** Thành viên 6 đã chạy kiểm thử và xác nhận kết quả.

**Người lập báo cáo:** Thành viên 6

**Ngày cập nhật:** 26/12/2026