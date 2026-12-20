# TEST REPORT – QUẢN LÝ LỤC TRÀ SỮA

## 1. Thông tin chung

- **Tên dự án:** Phần mềm quản lý Lục Trà Sữa
- **Hạng mục:** Kiểm thử phần mềm
- **Người thực hiện:** Thành viên 6
- **Công cụ:** Python, Pytest
- **Ngày kiểm thử:** 20/12/2026

## 2. Mục tiêu và phạm vi kiểm thử

Kiểm tra hoạt động của các chức năng thông qua kiểm thử tự động:

- Đăng nhập và đăng xuất.
- Đăng ký tài khoản.
- Quản lý sản phẩm.
- Quản lý kho nguyên liệu.
- Tính tổng tiền đơn hàng.

## 3. Kết quả kiểm thử

**Lệnh thực hiện:** `python -m pytest -v`

| Nội dung | Số lượng |
|---|---:|
| Tổng số test case | 49 |
| Passed | 39 |
| Failed | 10 |
| Tỷ lệ Passed | 79,59% |

### 3.1. Chi tiết kết quả

| Nhóm kiểm thử | Passed | Failed |
|---|---:|---:|
| Đăng nhập, đăng xuất | 14 | 0 |
| Đăng ký tài khoản | 1 | 5 |
| Quản lý sản phẩm | 0 | 5 |
| Các nhóm kiểm thử còn lại | 24 | 0 |
| **Tổng cộng** | **39** | **10** |

## 4. Phân tích lỗi

### 4.1. Kiểm thử quản lý sản phẩm

Có 5 test case thất bại. Các lỗi ghi nhận gồm BuildError khi tạo URL endpoint, hàm xử lý form không trả về response hợp lệ và yêu cầu xóa sản phẩm trả về HTTP 404.

Đề nghị thành viên phụ trách quản lý sản phẩm kiểm tra và hoàn thiện chức năng liên quan. Thành viên 6 ghi nhận lỗi và thực hiện kiểm thử lại sau khi chức năng được cập nhật.

### 4.2. Kiểm thử đăng ký tài khoản

Có 5 test case thất bại khi truy cập hoặc gửi dữ liệu đăng ký do ứng dụng không tìm thấy template `register.html`.

Test đăng ký thành công vẫn đạt vì chức năng chuyển hướng đến trang đăng nhập mà không cần hiển thị template đăng ký.

Đề nghị thành viên phụ trách kiểm tra và bổ sung template đăng ký phù hợp. Thành viên 6 sẽ kiểm thử lại sau khi được cập nhật.

### 4.3. Kiểm thử quản lý kho

Lỗi endpoint `products.index` được ghi nhận ở lần kiểm thử trước. Trong lần chạy toàn bộ bộ kiểm thử mới nhất, không còn test quản lý kho nào thất bại.

## 5. Đánh giá

- Các test đăng nhập, đăng xuất đều đạt.
- Test đăng ký thành công đạt, nhưng các test liên quan đến hiển thị và dữ liệu đăng ký chưa đạt do thiếu template.
- Các test quản lý sản phẩm chưa đạt.
- Các nhóm kiểm thử còn lại đều đạt trong lần chạy mới nhất.
- Tỷ lệ kiểm thử thành công đạt 79,59%.

Kết quả phản ánh trạng thái mã nguồn tại thời điểm thực hiện kiểm thử, chưa phải kết quả nghiệm thu cuối cùng của toàn bộ phần mềm.

## 6. Kết luận

Kết quả kiểm thử ghi nhận 39/49 trường hợp thành công, tương ứng 79,59%.

Có 10 test case chưa đạt, gồm 5 test liên quan đến quản lý sản phẩm và 5 test liên quan đến đăng ký tài khoản.

Các lỗi đã được ghi nhận để nhóm tiếp tục kiểm tra và xử lý. Sau khi các chức năng liên quan được hoàn thiện, cần chạy lại toàn bộ bộ kiểm thử và cập nhật báo cáo kết quả cuối cùng.

**Người thực hiện:** Thành viên 6
