# TEST REPORT – QUẢN LÝ LỤC TRÀ SỮA

## 1. Thông tin chung

- **Tên dự án:** Phần mềm quản lý Lục Trà Sữa
- **Hạng mục:** Kiểm thử phần mềm
- **Người thực hiện:** Thành viên 6
- **Công cụ:** Python, Pytest
- **Ngày kiểm thử:** 23/12/2026

## 2. Mục tiêu và phạm vi kiểm thử

Thực hiện kiểm thử tự động nhằm đánh giá hoạt động của các chức năng trong hệ thống, bao gồm:

- Đăng nhập và đăng xuất.
- Đăng ký tài khoản.
- Quản lý sản phẩm.
- Quản lý kho nguyên liệu.
- Tính tổng tiền đơn hàng.
- Các chức năng liên quan được xây dựng trong bộ kiểm thử.

## 3. Kết quả kiểm thử

**Lệnh thực hiện:**

```bash
python -m pytest -v
```

### 3.1. Tổng hợp kết quả

| Nội dung | Số lượng |
|---|---:|
| Tổng số test case | 65 |
| Passed | 53 |
| Failed | 12 |
| Tỷ lệ Passed | 81,54% |

Ngoài ra, quá trình kiểm thử ghi nhận 3 warnings và 3 subtests thành công.

### 3.2. Các nhóm kiểm thử chưa đạt

| Nhóm kiểm thử | Số test case Failed |
|---|---:|
| Đăng nhập, đăng xuất | 7 |
| Đăng ký tài khoản | 5 |
| **Tổng cộng** | **12** |

Các nhóm kiểm thử còn lại không ghi nhận test case thất bại trong lần chạy này.

## 4. Phân tích kết quả và lỗi

### 4.1. Kiểm thử đăng nhập và đăng xuất

Có 7 test case chưa đạt, liên quan đến các tình huống:

- Đăng nhập bằng mật khẩu không chính xác.
- Đăng nhập bằng tên tài khoản không tồn tại.
- Đăng nhập khi bỏ trống tên tài khoản.
- Đăng nhập khi bỏ trống mật khẩu.
- Đăng nhập bằng tài khoản không hoạt động.
- Đăng xuất.
- Kiểm tra khả năng tải trang đăng nhập.

Các trường hợp trên cần được kiểm tra thêm về cấu hình ứng dụng, môi trường kiểm thử, cách khởi tạo dữ liệu và quá trình xử lý xác thực.

Chưa đủ căn cứ để kết luận toàn bộ các lỗi này xuất phát từ mã nguồn của thành viên phụ trách xác thực. Cần đối chiếu với môi trường chạy thực tế và kiểm tra lại sau khi thống nhất cấu hình kiểm thử.

### 4.2. Kiểm thử đăng ký tài khoản

Có 5 test case chưa đạt, liên quan đến:

- Tải trang đăng ký.
- Gửi biểu mẫu đăng ký khi thiếu thông tin.
- Kiểm tra trường hợp xác nhận mật khẩu không khớp.
- Kiểm tra mật khẩu không đáp ứng yêu cầu.
- Kiểm tra tên tài khoản đã tồn tại.

Cần tiếp tục kiểm tra template đăng ký, route xử lý biểu mẫu, dữ liệu đầu vào và cơ chế kiểm tra tài khoản trùng lặp.

Các lỗi được ghi nhận để nhóm phụ trách chức năng đăng ký phối hợp kiểm tra và hoàn thiện. Thành viên 6 sẽ thực hiện kiểm thử lại sau khi có bản cập nhật.

### 4.3. Các nhóm kiểm thử còn lại

Các nhóm kiểm thử quản lý sản phẩm, quản lý kho nguyên liệu, tính tổng tiền đơn hàng và những nhóm liên quan khác không ghi nhận test case thất bại trong lần chạy toàn bộ bộ kiểm thử mới nhất.

Kết quả này phản ánh trạng thái kiểm thử tại thời điểm thực hiện, không đồng nghĩa với việc các chức năng đã được nghiệm thu hoàn toàn.

### 4.4. Kiểm thử riêng chức năng báo cáo

Trong lần kiểm thử riêng, nhóm test chức năng báo cáo ghi nhận **13/13 test case Passed**.

Đây là kết quả của lượt kiểm thử riêng, được ghi nhận bổ sung và không cộng thêm vào tổng số 65 test case của lần chạy toàn bộ nếu các test này đã nằm trong bộ kiểm thử chung.

## 5. Đánh giá

- Tổng số test case của lần kiểm thử toàn bộ là 65.
- Có 53 test case đạt và 12 test case chưa đạt.
- Tỷ lệ Passed đạt 81,54%.
- Các lỗi chưa đạt tập trung ở nhóm đăng nhập, đăng xuất và đăng ký tài khoản.
- Các nhóm kiểm thử còn lại không ghi nhận lỗi trong lần chạy mới nhất.
- Kiểm thử riêng chức năng báo cáo đạt 13/13 test case.

Kết quả trên phản ánh trạng thái mã nguồn và môi trường kiểm thử tại thời điểm thực hiện. Đây chưa phải kết quả nghiệm thu cuối cùng của toàn bộ phần mềm.

## 6. Kết luận và kiến nghị

Lần kiểm thử toàn bộ ghi nhận 53/65 test case thành công, tương ứng tỷ lệ Passed 81,54%. Có 12 test case chưa đạt, tập trung ở các chức năng đăng nhập, đăng xuất và đăng ký tài khoản.

Thành viên 6 đã tổng hợp kết quả, ghi nhận các trường hợp chưa đạt và xác định những nội dung cần phối hợp kiểm tra với các thành viên phụ trách chức năng liên quan.

**Kiến nghị:**

- Kiểm tra và hoàn thiện các trường hợp chưa đạt trong nhóm xác thực và đăng ký.
- Thống nhất cấu hình và dữ liệu giữa môi trường kiểm thử với môi trường chạy thực tế.
- Sau khi cập nhật mã nguồn, chạy lại toàn bộ bộ kiểm thử.
- Cập nhật báo cáo theo kết quả kiểm thử cuối cùng trước khi nghiệm thu và nộp dự án.

**Người thực hiện: Thành viên 6**