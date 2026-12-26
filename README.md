# NHÓM 18
# QUÁN LỤC TRÀ SỮA – HỆ THỐNG QUẢN LÝ QUÁN TRÀ SỮA

Dự án bài tập nhóm xây dựng hệ thống quản lý quán Lục Trà Sữa bằng Python Flask, SQL Server và HTML/CSS/JavaScript.

## 1. Giới thiệu dự án

Hệ thống hỗ trợ quản lý các hoạt động kinh doanh của quán Lục Trà Sữa, giúp việc quản lý dữ liệu và nghiệp vụ được thực hiện thuận tiện, chính xác và có hệ thống.

Dự án đồng thời giúp các thành viên thực hành quy trình phát triển phần mềm theo mô hình Scrum-Agile, quản lý công việc trên Jira và cộng tác thông qua GitHub.

## 2. Mục tiêu dự án

- Quản lý tài khoản và phân quyền người dùng.
- Quản lý sản phẩm và danh mục sản phẩm.
- Quản lý thông tin khách hàng và nhân viên.
- Quản lý giỏ hàng, đơn hàng và hóa đơn.
- Hỗ trợ xử lý thanh toán và khuyến mãi.
- Quản lý nguyên liệu, nhập kho và tồn kho.
- Thống kê và báo cáo tình hình kinh doanh.

## 3. Chức năng hệ thống

### 3.1. Quản lý tài khoản
- Đăng ký, đăng nhập và đăng xuất.
- Quản lý thông tin tài khoản.
- Phân quyền người dùng theo vai trò.

Phân quyền hiện tại của hệ thống:

| Chức năng | admin | staff |
|---|---|---|
| Tổng quan, đơn hàng, hóa đơn, khách hàng, xem sản phẩm | ✔ | ✔ |
| Thêm, sửa, xóa sản phẩm | ✔ | ✖ |
| Quản lý nhân viên | ✔ | ✖ |
| Quản lý kho nguyên liệu | ✔ | ✖ |
| Báo cáo, thống kê doanh thu | ✔ | ✖ |

### 3.2. Quản lý sản phẩm
- Hiển thị danh sách sản phẩm.
- Thêm, sửa, xóa sản phẩm.
- Quản lý danh mục và giá bán.
- Tìm kiếm sản phẩm.

### 3.3. Quản lý khách hàng và nhân viên
- Thêm, sửa, xóa thông tin khách hàng.
- Tìm kiếm khách hàng.
- Quản lý thông tin nhân viên.

### 3.4. Quản lý giỏ hàng và đơn hàng
- Thêm sản phẩm vào giỏ hàng.
- Cập nhật số lượng sản phẩm.
- Tạo và theo dõi đơn hàng.
- Xem chi tiết đơn hàng.

### 3.5. Quản lý thanh toán và kho
- Hỗ trợ xử lý thanh toán và khuyến mãi.
- Quản lý nhập kho nguyên liệu.
- Theo dõi số lượng tồn kho.
- Cập nhật biến động hàng hóa.
- Nhận thông báo nguyên liệu sắp hết, lô sắp hết hạn và hóa đơn chưa thanh toán.
- Đánh dấu đã đọc hoặc ẩn thông báo theo từng tài khoản.

### 3.6. Thống kê và báo cáo
- Thống kê doanh thu.
- Thống kê sản phẩm bán chạy.
- Theo dõi tình hình kinh doanh.
- Hỗ trợ quản lý kho và nguyên liệu.
- Theo dõi chi phí nguyên liệu và lãi gộp theo kỳ báo cáo.

## 4. Công nghệ sử dụng

- **Backend:** Python, Flask.
- **Database:** Microsoft SQL Server.
- **Frontend:** HTML5, CSS3, JavaScript.
- **Framework giao diện:** Bootstrap 5.
- **Quản lý mã nguồn:** Git và GitHub.
- **Quản lý công việc:** Jira theo mô hình Scrum-Agile.

## 7. Quy trình làm việc nhóm

Nhóm thực hiện dự án theo mô hình Scrum-Agile.

- **Sprint Planning:** Lập kế hoạch Sprint và phân chia công việc.
- **Daily Standup:** Cập nhật tiến độ thực hiện.
- **Sprint Review:** Đánh giá kết quả hoàn thành.
- **Sprint Retrospective:** Đánh giá và cải thiện quy trình làm việc.

### 7.1. Quy ước GitHub

- Mỗi thành viên làm việc trên nhánh riêng.
- Không push trực tiếp lên nhánh main.
- Commit message cần thể hiện rõ nội dung thay đổi.
- Sử dụng Pull Request để tích hợp code.
- Kiểm tra và xử lý xung đột trước khi merge.


### MÔ TẢ
·Mô tả: Dự án hướng đến việc số hóa quy trình quản lý và bán hàng tại các quán trà sữa,giúp thay thế các quản lý thủ công bằng sổ sách hoặc Excel. Dành cho Chủ quán, nhân viên của quán.Các chúc năng chính : đăng nhập, phân quyền, quản lý sản phẩm, danh mục,đơn hàng, khách hàng, nhân viên, thống kê....

·Công nghệ: 
Ngôn ngữ lập trình: Python, HTML5, CSS3, JavaScript.

Backend: Flask (Python).

Frontend: HTML, CSS, JavaScript, Bootstrap 5.

Cơ sở dữ liệu: Microsoft SQL Server.

Quản lý mã nguồn:  GitHub.

Quản lý dự án: Jira

Link Jira: https://dauthihoaian.atlassian.net/jira/software/projects/LUCTRASUA/boards/4/backlog?atlOrigin=eyJpIjoiOGExYzYwMzJmYTA4NGE5ZGIyM2Y5NGE5MWVlYzg4OWQiLCJwIjoiaiJ9

Web công khai:https://quanluc-tra-sua.onrender.com/

# CÀI ĐẶT VÀ CHẠY 
1. Yêu cầu hệ thống
Để chạy dự án, máy tính cần cài đặt:
Python: Phiên bản 3.13.x
Hệ quản trị cơ sở dữ liệu: Microsoft SQL Server (SQL Server Express hoặc phiên bản tương đương).
SQL Server Management Studio (SSMS): Quản lý cơ sở dữ liệu.
ODBC Driver 18 for SQL Server: Kết nối Python với SQL Server.
Visual Studio Code: Môi trường lập trình.
Git: Quản lý và tải mã nguồn.
2. Cài đặt thư viện

Bước 1: Clone dự án từ GitHub:

git clone -b fix https://github.com/lethitra2301-prog/QUAN-LY-LUC-TRA-SUA.git

Bước 2: Di chuyển vào thư mục dự án:

cd QUAN-LY-LUC-TRA-SUA

Bước 3: Tạo môi trường ảo Python:

python -m venv .venv

Kích hoạt môi trường trên Windows (PowerShell):

.\.venv\Scripts\Activate.ps1

Bước 4: Cài đặt các thư viện:

python -m pip install -r requirements.txt

Các thư viện chính bao gồm Flask, Flask-SQLAlchemy, SQLAlchemy, pyodbc, python-dotenv và các thư viện hỗ trợ khác.

3. Tạo cơ sở dữ liệu

Dự án sử dụng Microsoft SQL Server để lưu trữ dữ liệu khi chạy trên máy Windows.

Bước 1: Mở SQL Server Management Studio (SSMS).

Bước 2: Kết nối đến SQL Server, ví dụ:

localhost\SQLEXPRESS

Bước 3: Tạo cơ sở dữ liệu:

CREATE DATABASE QuanLucTraSua;
GO

Bước 4: Trong thư mục dự án, tạo file .env từ .env.example:

Copy-Item .env.example .env

Cấu hình kết nối trong .env:

SECRET_KEY=change-this-secret-key
 
DATABASE_URL=mssql+pyodbc:///?odbc_connect=DRIVER%3D%7BODBC+Driver+18+for+SQL+Server%7D%3BSERVER%3Dlocalhost%5CSQLEXPRESS%3BDATABASE%3DQuanLucTraSua%3BTrusted_Connection%3Dyes%3BTrustServerCertificate%3Dyes

Thay đổi tên SQL Server cho phù hợp với máy tính.

Bước 5: Khởi tạo các bảng dữ liệu:

python init_db.py

Dự án cũng cung cấp file database.sql để tham khảo cấu trúc cơ sở dữ liệu. Cần kiểm tra tính tương thích trước khi chạy script SQL trên database đã được khởi tạo.

4. Chạy chương trình

Sau khi hoàn tất cài đặt, mở Terminal trong Visual Studio Code và chạy:

python app.py

Nếu ứng dụng không tự khởi động máy chủ Flask, sử dụng:

python -m flask --app app run --debug

Sau khi chương trình khởi động thành công, truy cập:

http://127.0.0.1:5000/
Hệ thống cung cấp các chức năng quản lý tài khoản, sản phẩm, khách hàng, nhân viên, đơn hàng, hóa đơn, kho nguyên liệu và báo cáo thống kê.

5. Tài khoản dùng thử
Chạy dự án:
Tên tài khoản:admin/Admin@123
web render:admin/admin123456789
Thành viên

Mã SV     | Họ Tên                |GitHub              |Email commit                       |Vai trò

25S1020107|Lê Thị Trà           |  lethitra2301-prog |lethitra2301@gmail.com            |Nhóm trưởng

25S1020001|Đậu Thị Hoài An      |  DauThiHoaiAn17   |dauan141@gmail.com                |Thành viên

25S1020061|Nguyễn Ngọc Khánh Linh|khanhlinh14010     |khanhlinhnguyenngoc07@gmail.com    |Thành viên

25S1020071|Nguyễn Hồ Hà My       |nguyenhohamy2007   |nguyenhohamy2007as@gmail.com    |Thành viên

25S1020108|Phan Thị Quỳnh Trang  |  TrangPhan-lgmt    | miny06535@gmail.com            |Thành viên

25S1020099|Nguyễn Thị Diệu Thảo  |miaocao07           |nguyenthidieuthao07@gmail.com    |Thành viên
Phân công và đóng góp

Mã SV     |Họ và tên             |Nhiệm vụ chính                        |PR tiêu biểu              |Đóng góp (%)

25S1020107 |Lê Thị Trà           | Khỏi tạo dự án,đăng nhập, phân quyền | #26,#38,#48,#59             |  100
                                 
25S1020001 |Đậu Thị Hoài An  |Quản lý đơn hàng và hóa đơn,              | #4, #12, #17, #57, #58,#73|100
                                sửa lỗi, tạo web bằng render.com
25S1020061 |Nguyễn Ngọc Khánh Linh|Quản lý kho và thống kê                |#5, #13, #30, #55, #71      |   100

25S1020071 |Nguyễn Hồ Hà My       |giao diện, kiểm thử, tài liệu                    |#2, #8, #52, #53            |   100

25S1020108 |Phan Thị Quỳnh Trang  |quản lý khách hàng nhân viên           |#7, #11, #76, #83,#86       |   100

25S1020099 |Nguyễn Thị Diệu Thảo  |quản lý sản phẩm                       |#19, #31, #35, #64, #75     |   100
Ghi chú: Không có
