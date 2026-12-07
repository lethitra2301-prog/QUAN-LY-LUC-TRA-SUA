# QUÁN LỤC TRÀ SỮA – HỆ THỐNG QUẢN LÝ QUÁN TRÀ SỮA

> Dự án bài tập nhóm xây dựng **Hệ thống quản lý quán Lục Trà Sữa** bằng **Python Flask, SQL Server và HTML/CSS/JavaScript**, nhằm hỗ trợ quản lý hoạt động kinh doanh của quán, đồng thời giúp các thành viên thực hành quy trình phát triển phần mềm theo mô hình **Scrum-Agile**, quản lý công việc trên **Jira** và cộng tác thông qua **GitHub**.

---

## 1. Mục tiêu dự án

### 1.1. Mục tiêu quy trình

- Làm quen và thực hành quy trình phát triển phần mềm theo mô hình **Scrum-Agile**.
- Biết cách phân tích yêu cầu, xây dựng Product Backlog, chia Sprint và theo dõi tiến độ thực hiện.
- Thành thạo quản lý công việc trên Jira thông qua Epic, User Story, Task, Sub-task và Scrum Board.
- Thực hành làm việc nhóm trên GitHub thông qua Branch, Commit, Pull Request, Code Review và xử lý Merge Conflict.
- Rèn luyện kỹ năng phân tích, thiết kế, lập trình, kiểm thử và tích hợp các chức năng thành một hệ thống hoàn chỉnh.

### 1.2. Mục tiêu sản phẩm

Xây dựng một hệ thống website hỗ trợ quản lý hoạt động kinh doanh của quán Lục Trà Sữa, giúp các hoạt động quản lý được thực hiện thuận tiện, chính xác và có hệ thống.

Hệ thống hướng đến các mục tiêu:

- Quản lý tài khoản và phân quyền người dùng.
- Quản lý danh mục và thông tin sản phẩm.
- Quản lý khách hàng và nhân viên.
- Quản lý giỏ hàng, đơn hàng và hóa đơn.
- Hỗ trợ xử lý thanh toán và khuyến mãi.
- Quản lý nguyên liệu, hàng hóa và tồn kho.
- Hỗ trợ thống kê, báo cáo tình hình kinh doanh.

---

## 2. Mô tả hệ thống quản lý quán Lục Trà Sữa

### 2.1. Các chức năng cốt lõi

Hệ thống được xây dựng nhằm hỗ trợ các hoạt động quản lý và kinh doanh của quán trà sữa, bao gồm:

**1. Quản lý tài khoản và đăng nhập**

- Đăng ký tài khoản.
- Đăng nhập và đăng xuất.
- Quản lý thông tin tài khoản.
- Phân quyền người dùng theo vai trò.
- Kiểm soát quyền truy cập vào các chức năng của hệ thống.

**2. Quản lý sản phẩm**

- Hiển thị danh sách sản phẩm.
- Thêm sản phẩm mới.
- Cập nhật thông tin sản phẩm.
- Xóa hoặc ngừng kinh doanh sản phẩm.
- Quản lý danh mục sản phẩm.
- Tìm kiếm sản phẩm theo tên hoặc mã sản phẩm.
- Quản lý giá bán và thông tin sản phẩm.

**3. Quản lý khách hàng và nhân viên**

- Thêm, sửa, xóa thông tin khách hàng.
- Tìm kiếm khách hàng.
- Quản lý thông tin nhân viên.
- Cập nhật thông tin cá nhân và trạng thái hoạt động.
- Theo dõi thông tin khách hàng phục vụ hoạt động kinh doanh.

**4. Quản lý giỏ hàng và đơn hàng**

- Thêm sản phẩm vào giỏ hàng.
- Cập nhật số lượng sản phẩm.
- Xóa sản phẩm khỏi giỏ hàng.
- Tính tổng giá trị đơn hàng.
- Tạo đơn hàng mới.
- Theo dõi trạng thái xử lý đơn hàng.
- Xem chi tiết đơn hàng.

**5. Quản lý kho và báo cáo**

- Theo dõi số lượng hàng hóa và nguyên liệu.
- Quản lý hoạt động nhập kho.
- Cập nhật số lượng tồn kho.
- Theo dõi tình hình sử dụng và biến động hàng hóa.
- Thống kê doanh thu.
- Thống kê sản phẩm bán chạy.
- Hỗ trợ quản lý theo dõi tình hình kinh doanh của quán.

### 2.2. Các vai trò người dùng

Hệ thống dự kiến có các vai trò chính:

| Vai trò | Quyền hạn và nhiệm vụ |
|---|---|
| **Admin** | Quản lý toàn bộ hệ thống, tài khoản và phân quyền |
| **Manager** | Quản lý hoạt động kinh doanh, sản phẩm, nhân viên, kho và báo cáo |
| **Staff** | Thực hiện các nghiệp vụ bán hàng, đơn hàng và hỗ trợ khách hàng |
| **Customer** | Xem sản phẩm, lựa chọn sản phẩm và thực hiện các thao tác mua hàng được hệ thống hỗ trợ |

Quyền truy cập cụ thể của từng vai trò sẽ được thống nhất trong quá trình phân tích yêu cầu và triển khai chức năng.

### 2.3. Quy trình hoạt động cơ bản

Quy trình xử lý một đơn hàng được mô tả như sau:

1. **Truy cập hệ thống:** Người dùng đăng nhập theo tài khoản và quyền hạn được cấp.
2. **Xem sản phẩm:** Người dùng xem danh sách sản phẩm, danh mục và giá bán.
3. **Chọn sản phẩm:** Người dùng lựa chọn sản phẩm và thêm vào giỏ hàng.
4. **Xử lý giỏ hàng:** Hệ thống cho phép điều chỉnh số lượng, xóa sản phẩm và tính tổng tiền.
5. **Tạo đơn hàng:** Người dùng xác nhận thông tin đơn hàng.
6. **Thanh toán:** Hệ thống xử lý thông tin thanh toán và khuyến mãi nếu có.
7. **Hoàn tất đơn hàng:** Hệ thống lưu thông tin đơn hàng, chi tiết đơn hàng và trạng thái xử lý.
8. **Cập nhật quản lý:** Dữ liệu được sử dụng để hỗ trợ theo dõi hoạt động kinh doanh và thống kê báo cáo.

---

## 3. Kiến trúc và công nghệ

### 3.1. Công nghệ sử dụng

- **Backend:** Python, Flask – xử lý nghiệp vụ, định tuyến và kết nối cơ sở dữ liệu.
- **Database:** Microsoft SQL Server – lưu trữ thông tin tài khoản, sản phẩm, khách hàng, đơn hàng và các dữ liệu nghiệp vụ.
- **Frontend:** HTML5, CSS3, JavaScript – xây dựng giao diện và xử lý tương tác người dùng.
- **Framework giao diện:** Bootstrap 5 – hỗ trợ thiết kế giao diện responsive.
- **Quản lý mã nguồn:** Git và GitHub.
- **Quản lý công việc:** Jira theo mô hình Scrum-Agile.

### 3.2. Kiến trúc hệ thống

Hệ thống được tổ chức theo mô hình Client – Server:

```text
        [NGƯỜI DÙNG]
              |
              v
       [FRONTEND]
   HTML / CSS / JavaScript
        Bootstrap 5
              |
              v
        [FLASK BACKEND]
       Xử lý yêu cầu HTTP
              |
      +-------+-------+
      |       |       |
      v       v       v
   Account Products Orders
      |       |       |
      v       v       v
   Customers Inventory Reports
              |
              v
      [DATABASE LAYER]
         SQL Server
              |
              v
       [CƠ SỞ DỮ LIỆU]
  Tài khoản - Sản phẩm - Khách hàng
  Đơn hàng - Thanh toán - Kho hàng
```

### 3.3. Luồng xử lý yêu cầu

Ví dụ khi người dùng thêm sản phẩm mới:

1. Người dùng nhập thông tin sản phẩm trên giao diện HTML.
2. JavaScript hoặc biểu mẫu HTML gửi yêu cầu đến Flask.
3. Flask tiếp nhận và kiểm tra dữ liệu.
4. Backend thực hiện nghiệp vụ và truy vấn SQL Server.
5. SQL Server lưu thông tin sản phẩm.
6. Flask trả kết quả về giao diện.
7. Giao diện hiển thị thông báo thành công hoặc lỗi.

### 3.4. Cơ sở dữ liệu

Cơ sở dữ liệu được xây dựng trên SQL Server, dự kiến gồm các nhóm bảng:

| Nhóm chức năng | Các bảng dự kiến |
|---|---|
| Tài khoản | TaiKhoan |
| Nhân viên | NhanVien |
| Khách hàng | KhachHang |
| Sản phẩm | SanPham, DanhMuc |
| Đơn hàng | DonHang, ChiTietDonHang |
| Thanh toán | ThanhToan |
| Khuyến mãi | KhuyenMai |
| Kho hàng | NhaCungCap, PhieuNhap, ChiTietPhieuNhap |

Tên bảng và cấu trúc cột chính thức sẽ được thống nhất trong thiết kế cơ sở dữ liệu của nhóm.

---

## 4. Cấu trúc thư mục dự án (Đề xuất)
QUAN-LUC-TRA-SUA/
│
├── app.py
├── config.py
├── models.py
├── init_db.py
├── requirements.txt
│
├── auth.py
├── products.py
├── customers.py
├── employees.py
├── orders.py
├── inventory.py
├── reports.py
│
├── templates/
├── static/
│   └── css/
│       └── style.css
│
├── tests/
└── docs/

**Lưu ý:** Đây là cấu trúc thư mục đề xuất để mô tả kiến trúc tổng thể. 

---

## 5. Quy trình làm việc nhóm (Scrum-Agile + Jira + GitHub)

### 5.1. Phân công vai trò trong nhóm

Dự án được thực hiện bởi nhóm gồm 6 thành viên, mỗi thành viên phụ trách một nhóm chức năng.

| Thành viên | Phân công | Công việc chính |
|---|---|---|
| **Người 1** | Nền tảng và tài khoản | Cấu hình dự án, kết nối database, đăng nhập, đăng ký và phân quyền |
| **Người 2** | Quản lý sản phẩm | Danh mục, sản phẩm, thêm, sửa, xóa và tìm kiếm sản phẩm |
| **Người 3** | Khách hàng và nhân viên | Quản lý thông tin khách hàng và nhân viên |
| **Người 4** | Giỏ hàng và đơn hàng | Quản lý giỏ hàng, tạo đơn hàng, chi tiết đơn hàng và hóa đơn |
| **Người 5** | Thanh toán và kho | Xử lý thanh toán, khuyến mãi và quản lý nhập kho, tồn kho |
| **Người 6** | Quản trị và báo cáo | Quản lý hệ thống, thống kê, báo cáo, kiểm thử và tài liệu |

Các thành viên phối hợp để tích hợp chức năng, kiểm thử và hoàn thiện sản phẩm.

### 5.2. Quy trình Scrum-Agile

Nhóm thực hiện theo các hoạt động chính:

- **Sprint Planning:** Xác định mục tiêu Sprint, lựa chọn User Story và phân chia Task.
- **Daily Standup:** Cập nhật tiến độ, công việc đã hoàn thành và khó khăn đang gặp phải.
- **Sprint Review:** Trình bày các chức năng đã hoàn thành và nhận phản hồi.
- **Sprint Retrospective:** Đánh giá quá trình làm việc, xác định vấn đề và đề xuất cải thiện.

### 5.3. Quy ước Jira

- Mọi công việc cần được tạo thành ticket trên Jira trước khi thực hiện.
- Phân chia công việc theo Epic, User Story, Task và Sub-task.
- Các cột trên Jira Board:

  `To Do` → `In Progress` → `In Review` → `Done`

- Ước lượng độ khó bằng Story Points theo dãy Fibonacci: `1, 2, 3, 5, 8`.
- Mỗi thành viên cập nhật tiến độ công việc thường xuyên.

### 5.4. Quy ước GitHub

1. Không push trực tiếp lên nhánh `main`.
2. Mỗi thành viên tạo nhánh riêng cho chức năng được giao.
3. Quy ước đặt tên nhánh:

   - Tính năng mới: `feature/<ten-chuc-nang>`
   - Sửa lỗi: `fix/<ten-loi>`
   - Tài liệu: `docs/<ten-tai-lieu>`

4. Commit message cần ngắn gọn, thể hiện rõ nội dung thay đổi.

   Ví dụ:

   - `feat: add product management`
   - `fix: correct product validation`
   - `docs: update database documentation`

5. Sau khi hoàn thành chức năng, thành viên tạo Pull Request để đưa code vào nhánh tích hợp.
6. Mỗi Pull Request cần có ít nhất một thành viên khác kiểm tra và nhận xét trước khi merge.
7. Nhóm trưởng chịu trách nhiệm kiểm tra và quản lý việc tích hợp code.

### 5.5. Tiêu chuẩn hoàn thành (Definition of Done - DoD)

Một chức năng chỉ được xem là hoàn thành khi:

- [ ] Đáp ứng đầy đủ yêu cầu và tiêu chí nghiệm thu.
- [ ] Giao diện hoạt động đúng và dễ sử dụng.
- [ ] Backend xử lý đúng nghiệp vụ.
- [ ] Dữ liệu được lưu trữ và truy xuất chính xác từ SQL Server.
- [ ] Đã kiểm thử các trường hợp hợp lệ và không hợp lệ.
- [ ] Không còn lỗi nghiêm trọng ảnh hưởng đến chức năng khác.
- [ ] Pull Request đã được review và merge thành công.
- [ ] Tài liệu liên quan đã được cập nhật.

---
**Kết quả mong đợi:** Hoàn thiện một website quản lý quán Lục Trà Sữa có các chức năng nghiệp vụ cơ bản, dữ liệu được quản lý tập trung trên SQL Server, giao diện thân thiện, dễ sử dụng và có thể mở rộng trong tương lai. Đồng thời, các thành viên nắm được quy trình làm việc nhóm, quản lý công việc và phát triển phần mềm theo Scrum-Agile, Jira và GitHub.

