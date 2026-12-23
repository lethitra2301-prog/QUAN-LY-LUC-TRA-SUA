# Trạng thái tích hợp hóa đơn điện tử

## Trạng thái hiện tại

Tích hợp với nhà cung cấp hóa đơn điện tử chưa được triển khai vì nhóm chưa chọn
nhà cung cấp. Hóa đơn và PDF hiện có trong ứng dụng là chứng từ nội bộ; chúng
không thay thế hóa đơn điện tử hợp lệ và không gửi dữ liệu tới cơ quan thuế.

## Thông tin cần thống nhất trước khi triển khai

- Nhà cung cấp và môi trường thử nghiệm/sản xuất được chọn.
- Phương thức xác thực, thông tin kết nối và cách lưu bí mật trong biến môi trường.
- Dữ liệu bắt buộc, mẫu hóa đơn, quy tắc mã/số hóa đơn và xử lý thuế theo hướng dẫn
  của nhà cung cấp cùng người phụ trách kế toán.
- Quy trình phát hành, tra cứu, điều chỉnh, thay thế và hủy hóa đơn.
- Cách xử lý lỗi, thử lại an toàn, chống phát hành trùng và lưu mã tham chiếu từ
  nhà cung cấp.
- Người phụ trách kiểm thử nghiệm thu trên môi trường thử nghiệm trước khi bật
  phát hành thật.

Sau khi có các quyết định trên, việc tích hợp cần được triển khai và kiểm thử
riêng theo tài liệu API chính thức của nhà cung cấp. Không nhập thông tin xác
thực hoặc chứng thư số trực tiếp vào mã nguồn hay kho mã.
