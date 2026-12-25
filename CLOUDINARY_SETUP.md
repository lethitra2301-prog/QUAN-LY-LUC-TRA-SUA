# Tích hợp Cloudinary cho ảnh sản phẩm

## 1. Cài thư viện

```powershell
pip install -r requirements.txt
```

## 2. Cấu hình `.env`

Thêm ba biến sau vào file `.env` ở thư mục gốc (thay bằng thông tin trong Cloudinary Dashboard):

```env
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_api_key
CLOUDINARY_API_SECRET=your_api_secret
```

Không đưa `.env` lên GitHub và không chia sẻ API Secret.

## 3. Chuyển ảnh cũ lên Cloudinary

Sau khi cấu hình `.env`, chạy một lần:

```powershell
python migrate_images_to_cloudinary.py
```

Script chuyển ảnh cũ trong `static/uploads/products`, `static/uploads/toppings` và `static/uploads/combos` lên Cloudinary, rồi cập nhật URL vào trường `image_filename`. File ảnh gốc không bị xóa. Ảnh nào không tìm thấy file sẽ được báo và bỏ qua.

Nên sao lưu database trước khi chạy script.

## 4. Chạy website

```powershell
python app.py
```

Ảnh tải lên mới trong phần sản phẩm, topping và combo sẽ được lưu trên Cloudinary. Các URL Cloudinary được lưu vào `image_filename`; ảnh cũ dạng tên file vẫn được hiển thị từ `static/uploads`.

## 5. Khi triển khai lên máy chủ

Cấu hình ba biến `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` trong phần Environment Variables của máy chủ. Không commit file `.env`.
