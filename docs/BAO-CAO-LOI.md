# BÁO CÁO LỖI – QUẢN LÝ LỤC TRÀ SỮA

## 1. Mục đích

Ghi nhận và theo dõi các lỗi phát sinh trong quá trình kiểm thử phần mềm.

## 2. Danh sách lỗi

| Mã lỗi | Chức năng | Mô tả | Mức độ | Trạng thái |
|---|---|---|---|---|
| BUG001 | Đăng nhập | Chờ kiểm thử thực tế | Cao | Chưa xác nhận |
| BUG002 | Sản phẩm | Chờ kiểm thử thực tế | Trung bình | Chưa xác nhận |
| BUG003 | Khách hàng | Chờ kiểm thử thực tế | Trung bình | Chưa xác nhận |
| BUG004 | Bán hàng | Chờ kiểm thử thực tế | Cao | Chưa xác nhận |
| BUG005 | Hóa đơn | Chờ kiểm thử thực tế | Trung bình | Chưa xác nhận |

## 3. Quy trình xử lý lỗi

1. Tiến hành kiểm thử chức năng.
2. Ghi nhận lỗi nếu phát hiện.
3. Xác định mức độ nghiêm trọng.
4. Thông báo cho thành viên phụ trách.
5. Kiểm tra lại sau khi sửa lỗi.
6. Cập nhật trạng thái.

## 4. Quy ước trạng thái

- Chưa xác nhận: Chưa kiểm tra lỗi thực tế.
- Đang xử lý: Lỗi đã được xác nhận và đang sửa.
- Đã sửa: Lỗi đã được sửa.
- Đã kiểm tra lại: Đã kiểm thử lại sau khi sửa.

## 5. Lưu ý

Chỉ cập nhật lỗi khi có kết quả kiểm thử thực tế. Không ghi nhận lỗi giả định thành lỗi đã phát sinh.