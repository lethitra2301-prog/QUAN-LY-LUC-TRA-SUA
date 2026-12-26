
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

## 5. Cấu trúc thư mục dự án

```text
QUAN-LUC-TRA-SUA/
│
├── app.py
├── config.py
├── models.py
├── init_db.py
├── auth.py
├── products.py
├── customers.py
├── employees.py
├── orders.py
├── inventory.py
├── notifications.py
├── reports.py
│
├── templates/
├── static/
├── tests/
└── docs/
```

## 6. Phân công thành viên

| Thành viên | Phân công | Công việc chính |
|---|---|---|
| Người 1 | Nền tảng và tài khoản | Cấu hình dự án, database, đăng nhập, đăng ký và phân quyền |
| Người 2 | Quản lý sản phẩm | Quản lý danh mục, thêm, sửa, xóa và tìm kiếm sản phẩm |
| Người 3 | Khách hàng và nhân viên | Quản lý thông tin khách hàng và nhân viên |
| Người 4 | Giỏ hàng và đơn hàng | Quản lý giỏ hàng, tạo đơn hàng, chi tiết đơn hàng và hóa đơn |
| Người 5 | Thanh toán và kho | Xử lý thanh toán, khuyến mãi và quản lý nhập kho, tồn kho |
| Người 6 | Quản trị và báo cáo | Quản lý hệ thống, thống kê, báo cáo, kiểm thử và tài liệu |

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

## 8. Đóng góp của thành viên 5

### Quản lý kho và báo cáo

Các file đã thực hiện:

| STT | File | Nội dung đóng góp |
|---|---|---|
| 1 | `inventory.py` | Xây dựng chức năng quản lý kho nguyên liệu |
| 2 | `reports.py` | Xây dựng chức năng thống kê và báo cáo |
| 3 | `templates/inventory.html` | Thiết kế giao diện quản lý kho |
| 4 | `templates/reports.html` | Thiết kế giao diện báo cáo |

### Lịch sử commit minh chứng

- `8f37645` – feat: Add inventory management
- `9423753` – feat: Add sales reports
- `73a47ff` – feat: Design inventory interface
- `6dd8e1b` – feat: Design reports interface
- `2df1703` – docs: Add member 5 contribution to README

Các thay đổi chức năng đã được tích hợp vào dự án thông qua Pull Request #5. Các commit trên nhánh minh chứng được sử dụng để thể hiện quá trình thực hiện từng phần công việc.

  --- 
  
**Kết quả mong đợi:** Hoàn thiện hệ thống quản lý quán Lục Trà Sữa với các chức năng nghiệp vụ cơ bản, hỗ trợ quản lý hoạt động kinh doanh và thực hành quy trình phát triển phần mềm theo Scrum-Agile.

## 9. Đóng góp của thành viên 1

### Nền tảng dự án, tài khoản và phân quyền

Các file đã thực hiện:

| STT | File | Nội dung đóng góp |
|---|---|---|
| 1 | `config.py` | Cấu hình dự án, đọc biến môi trường từ file `.env` |
| 2 | `models.py` | Xây dựng model User và các model nghiệp vụ dùng chung |
| 3 | `init_db.py` | Khởi tạo database, tài khoản mặc định và dữ liệu mẫu |
| 4 | `auth.py`, `member1_auth/` | Đăng ký, đăng nhập, đăng xuất và phân quyền theo vai trò |
| 5 | `templates/login.html`, `templates/register.html` | Giao diện đăng nhập và đăng ký tài khoản |
| 6 | `tests/test_auth*.py`, `tests/test_register.py`, `tests/test_permissions.py`, `tests/test_route_permissions.py` | Kiểm thử tài khoản và phân quyền |

Ghi chú hoàn thiện trong đợt làm lại trên nhánh `fix`:

- Áp dụng phân quyền thực tế trên route: quản lý nhân viên, kho nguyên liệu, báo cáo và thêm/sửa/xóa sản phẩm yêu cầu vai trò admin; các menu quản trị được ẩn với tài khoản staff.
- Bổ sung liên kết đăng ký tài khoản trên trang đăng nhập.
- Thay `datetime.utcnow()` (đã deprecated trên Python 3.13) bằng `datetime.now(timezone.utc)`.
- `init_db.py` khởi tạo thêm tài khoản staff và dữ liệu mẫu kho, khách hàng, nhân viên.
- Bổ sung kiểm thử CRUD khách hàng, nhân viên và phân quyền cấp route.

## 10. Hướng dẫn chạy dự án

1. Cài đặt thư viện:

```powershell
pip install -r requirements.txt
```

2. Chọn cách kết nối database:

- **Chạy cục bộ với dữ liệu mẫu (mặc định):** không cần tạo `.env` hoặc đặt `DATABASE_URL`. Khi chạy `py app.py`, ứng dụng tự tạo SQLite tại `instance/quan_luc_tra_sua.sqlite` và dữ liệu mẫu nếu database còn trống. Tài khoản mẫu: `admin` / `Admin@123` hoặc `staff` / `Staff@123`. Mỗi máy có bản dữ liệu riêng; thay đổi không tự đồng bộ giữa các máy.
- **Dùng database SQL Server riêng trên máy:** tạo `.env` theo `.env.example`, điều chỉnh `SERVER` trỏ tới instance SQL Server (ví dụ `localhost\SQLEXPRESS`) và `DATABASE` trùng với database đã tạo (`QuanLucTraSua`). Sau đó tạo schema và dữ liệu mẫu:

```powershell
python init_db.py
```

3. Chạy ứng dụng:

```powershell
python app.py
```

Mở trình duyệt tại `http://127.0.0.1:5000`. Với database SQL Server riêng, tài khoản mẫu do `init_db.py` tạo:

- Quản trị: `admin` / `Admin@123`
- Nhân viên: `staff` / `Staff@123`

4. Chạy kiểm thử:

```powershell
python -m pytest tests -q
```
