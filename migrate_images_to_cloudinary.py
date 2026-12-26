"""Chuyển ảnh cũ trong static/uploads lên Cloudinary và cập nhật database.

Chạy thủ công sau khi đã điền 3 biến CLOUDINARY_* trong file .env:
    python migrate_images_to_cloudinary.py

Script bỏ qua ảnh đã là URL http(s), không xóa file ảnh gốc.
"""
from pathlib import Path

import cloudinary
import cloudinary.uploader

from app import app
from extensions import db
from models import Product, Topping, ProductCombo


def main():
    with app.app_context():
        cloud_name = app.config.get("CLOUDINARY_CLOUD_NAME")
        api_key = app.config.get("CLOUDINARY_API_KEY")
        api_secret = app.config.get("CLOUDINARY_API_SECRET")

        if not all((cloud_name, api_key, api_secret)):
            raise SystemExit(
                "Thiếu cấu hình Cloudinary. Hãy kiểm tra 3 biến CLOUDINARY_* trong .env."
            )

        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True,
        )

        groups = (
            ("products", Product),
            ("toppings", Topping),
            ("combos", ProductCombo),
        )
        uploaded = 0
        skipped = 0

        try:
            for folder, model in groups:
                for record in model.query.all():
                    old_value = (record.image_filename or "").strip()
                    if not old_value:
                        skipped += 1
                        continue
                    if old_value.startswith(("https://", "http://")):
                        skipped += 1
                        continue

                    filename = Path(old_value.replace("\\", "/")).name
                    local_path = (
                        Path(app.root_path)
                        / "static"
                        / "uploads"
                        / folder
                        / filename
                    )
                    if not local_path.is_file():
                        print(
                            f"BỎ QUA: {model.__name__} id={record.id}: "
                            f"không tìm thấy {local_path}"
                        )
                        skipped += 1
                        continue

                    result = cloudinary.uploader.upload(
                        str(local_path),
                        folder=f"quan_ly_tra_sua/{folder}",
                        public_id=f"legacy_{folder}_{record.id}",
                        overwrite=True,
                        resource_type="image",
                    )
                    record.image_filename = result["secure_url"]
                    uploaded += 1
                    print(f"ĐÃ TẢI: {model.__name__} id={record.id}")

            db.session.commit()
            print(f"Hoàn tất: {uploaded} ảnh đã chuyển, {skipped} ảnh được bỏ qua.")
            print("Ảnh gốc trong static/uploads vẫn được giữ nguyên.")
        except Exception:
            db.session.rollback()
            raise
        finally:
            db.session.remove()


if __name__ == "__main__":
    main()
