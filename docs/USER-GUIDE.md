# HƯỚNG DẪN SỬ DỤNG PHẦN MỀM QUẢN LÝ LỤC TRÀ SỮA

## 1. Giới thiệu

Phần mềm Quản lý Lục Trà Sữa được xây dựng nhằm hỗ trợ quản lý hoạt động kinh doanh của cửa hàng, giúp việc quản lý sản phẩm, khách hàng, nhân viên, đơn hàng, hóa đơn và kho hàng thuận tiện hơn.

## 2. Yêu cầu hệ thống

- Hệ điều hành: Windows.
- Ngôn ngữ lập trình: Python.
- Framework: Flask.
- Cơ sở dữ liệu: SQL Server.
- Trình duyệt: Google Chrome hoặc Microsoft Edge.

## 3. Cài đặt phần mềm

**Bước 1:** Tải mã nguồn dự án từ GitHub.

**Bước 2:** Mở thư mục dự án bằng Visual Studio Code.

**Bước 3:** Tạo môi trường ảo và cài đặt thư viện theo file requirements.txt (nếu có).

**Bước 4:** Cấu hình kết nối cơ sở dữ liệu trong file `.env`.

**Bước 5:** Khởi tạo cơ sở dữ liệu bằng lệnh:

```bash
python init_db.py
```

**Bước 6:** Khởi chạy phần mềm:

```bash
python app.py
```

**Bước 7:** Mở trình duyệt và truy cập:

```text
http://127.0.0.1:5000
```

## 4. Hướng dẫn sử dụng các chức năng

### 4.1. Đăng nhập

- Truy cập địa chỉ phần mềm.
- Nhập tên tài khoản và mật khẩu.
- Nhấn nút đăng nhập để truy cập hệ thống.

### 4.2. Quản lý sản phẩm

- Xem danh sách sản phẩm.
- Thêm sản phẩm mới.
- Chỉnh sửa thông tin sản phẩm.
- Xóa sản phẩm.
- Tìm kiếm sản phẩm theo tên.

### 4.3. Quản lý khách hàng và nhân viên

- Theo dõi danh sách khách hàng, nhân viên.
- Thêm thông tin mới.
- Chỉnh sửa thông tin.
- Tìm kiếm và quản lý dữ liệu.

### 4.4. Quản lý đơn hàng và hóa đơn

- Tìm đơn theo mã đơn, tên hoặc số điện thoại khách hàng; lọc theo ngày và trạng thái, sắp xếp và phân trang.
- Tạo đơn với khách hàng đã lưu hoặc nhập tên, số điện thoại khách lẻ; chọn sản phẩm, số lượng, ghi chú tùy chỉnh cho từng món, địa chỉ giao hàng và phương thức thanh toán.
- Quản lý mã giảm giá theo phần trăm hoặc số tiền, thời hạn, giá trị đơn tối thiểu và giới hạn lượt sử dụng.
- Nhân viên có thể tạo đơn và cập nhật trạng thái xử lý; chỉ quản trị viên được sửa nội dung đơn, hủy hoặc mở lại đơn đã hủy.
- Xem thông tin đơn, sản phẩm, giảm giá, tổng tiền và trạng thái hóa đơn.
- Lập tối đa một hóa đơn cho mỗi đơn hàng; lọc, tìm, sắp xếp, phân trang và xuất danh sách hóa đơn ra CSV.
- Ghi nhận thanh toán một phần/nhiều lần, theo dõi số dư, đổi phương thức, hoàn tiền hoặc hủy hóa đơn theo quyền.
- In hóa đơn, tải PDF hoặc gửi PDF qua email khi đã cấu hình SMTP.
- Hóa đơn hiện chưa áp dụng thuế; tích hợp hóa đơn điện tử đang chờ nhóm chọn nhà cung cấp. PDF hiện tại không thay thế hóa đơn điện tử hợp lệ.

Các bảng phụ trợ cho mã giảm giá, thông tin đơn và giao dịch hóa đơn được tạo bởi `db.create_all()` trong `init_db.py` khi khởi tạo ứng dụng.
Xem [hướng dẫn cấu hình SMTP](./EMAIL-SETUP.md) trước khi bật gửi email trên Render.
Xem [trạng thái tích hợp hóa đơn điện tử](./E-INVOICE-STATUS.md) để biết các quyết định còn cần thống nhất.

### 4.5. Quản lý kho và báo cáo

- Theo dõi thông tin hàng tồn kho.
- Quản lý hoạt động nhập, xuất kho.
- Cấu hình định mức nguyên liệu cho từng sản phẩm; khi đơn chuyển sang “Đang xử lý”, hệ thống kiểm tra và trừ kho tự động.
- Nếu đơn đang xử lý bị hủy trước khi giao, hệ thống hoàn nguyên liệu về kho và lưu lịch sử biến động.
- Xem báo cáo hoạt động kinh doanh.

Các bảng định mức sản phẩm và biến động kho theo đơn hàng được tạo bởi `db.create_all()` khi khởi tạo ứng dụng.

## 5. Lưu ý khi sử dụng

- Nhập thông tin chính xác và đầy đủ.
- Không chia sẻ tài khoản đăng nhập.
- Kiểm tra dữ liệu trước khi lưu.
- Không tự ý thay đổi cấu hình cơ sở dữ liệu.

## 6. Hỗ trợ và xử lý sự cố

Khi gặp lỗi trong quá trình sử dụng, người dùng cần ghi nhận nội dung lỗi và thông báo cho người phụ trách để được kiểm tra, xử lý.

