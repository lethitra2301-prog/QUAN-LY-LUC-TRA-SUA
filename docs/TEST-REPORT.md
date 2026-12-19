# TEST REPORT – QUẢN LÝ LỤC TRÀ SỮA

# TEST REPORT – QUẢN LÝ LỤC TRÀ SỮA

## 1. Thông tin chung

- **Tên dự án:** Phần mềm quản lý Lục Trà Sữa
- **Hạng mục:** Kiểm thử phần mềm
- **Người thực hiện:** Thành viên 6
- **Công cụ:** Python, Pytest
- **Ngày kiểm thử:** 19/12/2026

## 2. Mục tiêu và phạm vi kiểm thử

Kiểm tra hoạt động của các chức năng thông qua kiểm thử tự động:

- Đăng nhập và đăng xuất.
- Quản lý sản phẩm.
- Quản lý kho nguyên liệu.
- Tính tổng tiền đơn hàng.

## 3. Kết quả kiểm thử

Lệnh thực hiện: `python -m pytest -v`

| Nội dung | Số lượng |
|---|---:|
| Tổng số test case | 36 |
| Passed | 28 |
| Failed | 8 |
| Tỷ lệ Passed | 77,78% |

### Chi tiết kết quả

| Nhóm kiểm thử | Passed | Failed |
|---|---:|---:|
| Đăng nhập, đăng xuất | 7 | 0 |
| Quản lý kho | 6 | 1 |
| Tính tổng tiền đơn hàng | 15 | 0 |
| Quản lý sản phẩm | 0 | 7 |
| **Tổng cộng** | **28** | **8** |

## 4. Phân tích lỗi

### 4.1. Kiểm thử quản lý sản phẩm

Có 7 test case thất bại do các đường dẫn kiểm thử sản phẩm trả về HTTP 404.

Qua kiểm tra sơ bộ, file `products.py` hiện mới khai báo Blueprint, chưa có các route xử lý tương ứng.

Đây là vấn đề cần được thành viên phụ trách chức năng sản phẩm kiểm tra và hoàn thiện. Thành viên 6 không tự ý sửa code chức năng.

### 4.2. Kiểm thử trang quản lý kho

Test `test_inventory_page_after_login` thất bại do template `base.html` gọi endpoint `products.index` nhưng endpoint này chưa tồn tại trong môi trường kiểm thử.

Cần kiểm tra lại sau khi các route sản phẩm được hoàn thiện.

## 5. Đánh giá

- Các test đăng nhập, đăng xuất và tính tổng tiền đơn hàng đều đạt.
- Phần lớn test quản lý kho đạt.
- Các test sản phẩm chưa đạt do thiếu route tương ứng trong mã nguồn được kiểm thử.
- Kết quả kiểm thử phản ánh trạng thái hiện tại của mã nguồn tại thời điểm chạy test.
- Tỷ lệ kiểm thử thành công đạt 77,78%.

## 6. Kết luận

Kết quả kiểm thử đạt 28/36 trường hợp, tương ứng 77,78%.

Có 8 test case chưa đạt, bao gồm 7 test liên quan đến quản lý sản phẩm và 1 test liên quan đến trang quản lý kho. Các lỗi đã được ghi nhận để nhóm tiếp tục kiểm tra và xử lý.

Sau khi các chức năng liên quan được hoàn thiện, cần chạy lại toàn bộ bộ kiểm thử để xác nhận kết quả.

**Người thực hiện:** Thành viên 6