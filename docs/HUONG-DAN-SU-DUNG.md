# HƯỚNG DẪN SỬ DỤNG PHẦN MỀM QUẢN LÝ LỤC TRÀ SỮA

## 1. Giới thiệu

Phần mềm Quản lý Lục Trà Sữa hỗ trợ cửa hàng quản lý sản phẩm, khách hàng, nhân viên, đơn hàng, hóa đơn và kho hàng.

## 2. Yêu cầu hệ thống

- Hệ điều hành: Windows.
- Ngôn ngữ lập trình: Python.
- Framework: Flask.
- Cơ sở dữ liệu: SQL Server.
- Trình duyệt: Google Chrome hoặc Microsoft Edge.

## 3. Cài đặt phần mềm

**Bước 1:** Tải mã nguồn dự án từ GitHub.

**Bước 2:** Mở thư mục dự án bằng Visual Studio Code.

**Bước 3:** Tạo môi trường ảo và cài đặt các thư viện cần thiết.

**Bước 4:** Cấu hình kết nối cơ sở dữ liệu trong file `.env`.

**Bước 5:** Khởi tạo cơ sở dữ liệu:

```bash
python init_db.py
```

**Bước 6:** Khởi chạy phần mềm:

```bash
python app.py
```

**Bước 7:** Truy cập địa chỉ:

```text
http://127.0.0.1:5000
```

## 4. Hướng dẫn sử dụng

### 4.1. Đăng nhập

- Truy cập phần mềm.
- Nhập tên tài khoản và mật khẩu.
- Nhấn nút đăng nhập.

### 4.2. Quản lý sản phẩm

- Xem danh sách sản phẩm.
- Thêm sản phẩm mới.
- Chỉnh sửa thông tin sản phẩm.
- Xóa sản phẩm.
- Tìm kiếm sản phẩm.

### 4.3. Quản lý khách hàng và nhân viên

- Xem danh sách khách hàng, nhân viên.
- Thêm thông tin mới.
- Chỉnh sửa và quản lý thông tin.

### 4.4. Quản lý đơn hàng và hóa đơn

- Tạo đơn hàng.
- Theo dõi danh sách đơn hàng.
- Xem chi tiết đơn hàng và hóa đơn.

### 4.5. Quản lý kho và báo cáo

- Theo dõi hàng tồn kho.
- Quản lý nhập, xuất kho.
- Xem báo cáo kinh doanh.

## 5. Lưu ý khi sử dụng

- Nhập dữ liệu chính xác.
- Kiểm tra thông tin trước khi lưu.
- Không chia sẻ tài khoản cho người khác.
- Không tự ý thay đổi cấu hình hệ thống.

## 6. Hỗ trợ

Khi gặp sự cố, người dùng cần ghi nhận lỗi và thông báo cho thành viên phụ trách để được hỗ trợ.