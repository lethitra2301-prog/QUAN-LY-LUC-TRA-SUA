# HƯỚNG DẪN SỬ DỤNG PHẦN MỀM QUẢN LÝ LỤC TRÀ SỮA

## 1. Giới thiệu

Phần mềm Quản lý Lục Trà Sữa được xây dựng nhằm hỗ trợ quản lý hoạt động kinh doanh của cửa hàng, bao gồm quản lý sản phẩm, khách hàng, nhân viên, đơn hàng, hóa đơn và kho hàng.

## 2. Yêu cầu hệ thống

- Hệ điều hành: Windows 10 trở lên.
- Ngôn ngữ lập trình: Python.
- Framework: Flask.
- Cơ sở dữ liệu: Microsoft SQL Server.
- Trình điều khiển kết nối: ODBC Driver tương thích với SQL Server.
- Trình duyệt: Google Chrome hoặc Microsoft Edge.
- Công cụ lập trình: Visual Studio Code.
## 3. Cài đặt phần mềm

**Bước 1:** Tải mã nguồn dự án từ GitHub và giải nén (nếu tải file ZIP).

**Bước 2:** Mở thư mục dự án bằng Visual Studio Code.

**Bước 3:** Mở Terminal tại thư mục dự án và tạo môi trường ảo:

```bash
python -m venv .venv
```

**Bước 4:** Kích hoạt môi trường ảo trên Windows:

```powershell
.venv\Scripts\Activate.ps1
```

**Bước 5:** Cài đặt các thư viện cần thiết:

```bash
python -m pip install -r requirements.txt
```

**Bước 6:** Cấu hình biến môi trường `DATABASE_URL` và `SECRET_KEY` trong file `.env` theo hướng dẫn cấu hình của nhóm. Đảm bảo SQL Server và trình điều khiển ODBC phù hợp đã được cài đặt.

**Bước 7:** Khởi tạo cơ sở dữ liệu theo hướng dẫn của nhóm.

**Bước 8:** Khởi động ứng dụng:

```bash
python app.py
```

**Bước 9:** Mở trình duyệt và truy cập:

```text
http://127.0.0.1:5000
```

## 4. Hướng dẫn sử dụng

### 4.1. Đăng nhập và đăng xuất

**Đăng nhập:**
1. Khởi động ứng dụng và truy cập địa chỉ `http://127.0.0.1:5000`.
2. Nhập tên tài khoản và mật khẩu.
3. Nhấn nút Đăng nhập để truy cập hệ thống.

**Đăng xuất:**
1. Chọn chức năng Đăng xuất trên giao diện.
2. Hệ thống kết thúc phiên đăng nhập.

### 4.2. Quản lý sản phẩm

Đường dẫn dự kiến: `/products`.

Chức năng quản lý sản phẩm được thiết kế để hỗ trợ:
- Xem danh sách sản phẩm.
- Thêm sản phẩm mới.
- Chỉnh sửa thông tin sản phẩm.
- Xóa sản phẩm.
- Tìm kiếm sản phẩm.

Lưu ý: Cần hoàn thiện và kiểm thử các chức năng trước khi đưa vào sử dụng chính thức.

### 4.3. Quản lý khách hàng

Đường dẫn: `/customers`.

Các thao tác:
- Xem danh sách khách hàng.
- Thêm khách hàng mới.
- Chỉnh sửa thông tin khách hàng.
- Xóa khách hàng.

### 4.4. Quản lý nhân viên

Đường dẫn: `/employees`.

Các thao tác:
- Xem danh sách nhân viên.
- Thêm nhân viên mới.
- Chỉnh sửa thông tin nhân viên.
- Xóa nhân viên.

### 4.5. Quản lý đơn hàng

Đường dẫn: `/orders`.

Các thao tác:
- Xem danh sách đơn hàng.
- Tạo đơn hàng mới.
- Xem chi tiết đơn hàng.
- Cập nhật trạng thái đơn hàng.
- Xem thống kê đơn hàng.
- Xuất dữ liệu đơn hàng.

### 4.6. Quản lý kho

Đường dẫn: `/inventory`.

Các thao tác:
- Theo dõi nguyên liệu và số lượng tồn kho.
- Quản lý thông tin nguyên liệu.
- Thêm nguyên liệu mới kèm ảnh minh họa JPG, JPEG, PNG hoặc WEBP.
- Ghi nhận hoạt động nhập, xuất kho.
- Mở tab Định mức để thêm, chỉnh sửa hoặc xóa lượng nguyên liệu cần dùng
  cho từng sản phẩm.
- Xem cảnh báo theo từng lô đã hết hạn hoặc sẽ hết hạn trong 7 ngày ở Tổng
  quan và đầu trang kho nguyên liệu.
- Lập phiếu hủy nguyên liệu bằng cách nhập nguyên liệu, số lượng, ngày hủy,
  lý do và chọn nhân viên (hoặc chọn “Khác” để nhập tên).
- Khi lưu phiếu hủy, hệ thống tự giảm tồn kho theo lô có hạn sử dụng sớm nhất
  trước và lưu lại lịch sử hủy.

### 4.7. Báo cáo

Đường dẫn: `/reports`.

Các thao tác:
- Xem báo cáo kinh doanh.
- Lựa chọn khoảng thời gian báo cáo.
- Xuất dữ liệu báo cáo.

Lưu ý: Các chức năng cần được kiểm tra trên ứng dụng thực tế trước khi sử dụng chính thức.


## 6. Xử lý một số vấn đề thường gặp

- **Không khởi động được ứng dụng:** Kiểm tra môi trường ảo và cài đặt đầy đủ thư viện trong `requirements.txt`.
- **Không kết nối được cơ sở dữ liệu:** Kiểm tra SQL Server, ODBC Driver và thông tin `DATABASE_URL`.
- **Không truy cập được trang:** Kiểm tra ứng dụng đã khởi động và địa chỉ truy cập có chính xác hay không.
- **Chức năng phát sinh lỗi:** Ghi nhận thông báo lỗi và liên hệ thành viên phụ trách chức năng.

## 7. Lưu ý khi sử dụng

- Nhập dữ liệu chính xác và đầy đủ.
- Kiểm tra thông tin trước khi lưu.
- Không chia sẻ tài khoản cho người khác.
- Không chia sẻ file cấu hình chứa thông tin bí mật.
- Đăng xuất sau khi kết thúc sử dụng.
- Liên hệ thành viên phụ trách khi phát hiện lỗi phần mềm.

## 8. Thông tin thực hiện

- Tên dự án: Quản lý Lục Trà Sữa.
- Công nghệ: Python, Flask, SQL Server.
- Thành viên phụ trách giao diện, kiểm thử và tài liệu: Thành viên 6.