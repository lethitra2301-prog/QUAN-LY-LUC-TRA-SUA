
import cloudinary
import cloudinary.uploader
from flask import current_app, url_for
from werkzeug.utils import secure_filename


ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}


def save_image_to_cloudinary(file, folder="products"):
    current_app.logger.warning("DEBUG: DA GOI HAM save_image_to_cloudinary")

    """Upload an allowed image and return its secure URL and public ID."""
    if not file or not file.filename:
        return None

    filename = secure_filename(file.filename)
    if (
        "." not in filename
        or filename.rsplit(".", 1)[1].lower() not in ALLOWED_IMAGE_EXTENSIONS
    ):
        raise ValueError("Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP.")

    required_settings = (
        current_app.config.get("CLOUDINARY_CLOUD_NAME"),
        current_app.config.get("CLOUDINARY_API_KEY"),
        current_app.config.get("CLOUDINARY_API_SECRET"),
    )

    current_app.logger.warning(
        "CLOUDINARY CONFIG STATUS: "
        "CLOUD_NAME=%s | API_KEY=%s | API_SECRET=%s",
        bool(required_settings[0]),
        bool(required_settings[1]),
        bool(required_settings[2]),
    )

    if not all(required_settings):
        raise ValueError(
            "Chưa cấu hình Cloudinary. Vui lòng kiểm tra CLOUDINARY_CLOUD_NAME, "
            "CLOUDINARY_API_KEY và CLOUDINARY_API_SECRET trong file .env."
        )

    cloudinary.config(
        cloud_name=required_settings[0],
        api_key=required_settings[1],
        api_secret=required_settings[2],
        secure=True,
    )

    try:
        result = cloudinary.uploader.upload(
            file,
            folder=f"quan_ly_tra_sua/{folder}",
            resource_type="image",
            use_filename=False,
            unique_filename=True,
            overwrite=False,
        )
    except Exception as error:
        current_app.logger.exception("Không thể tải ảnh lên Cloudinary")
        raise ValueError(
            "Tải ảnh lên Cloudinary thất bại. Vui lòng thử lại."
        ) from error

    secure_url = result.get("secure_url")
    public_id = result.get("public_id")
    if not secure_url or not public_id:
        raise ValueError("Cloudinary không trả về thông tin ảnh hợp lệ.")

    return secure_url, public_id


def delete_cloudinary_assets(public_ids):
    """Delete uploaded images if saving their database records fails."""
    for public_id in public_ids:
        try:
            cloudinary.uploader.destroy(public_id, resource_type="image")
        except Exception:
            current_app.logger.exception(
                "Không thể dọn ảnh Cloudinary sau khi database rollback: %s",
                public_id,
            )


def get_product_image_url(image):
    """
    Hỗ trợ hiển thị cả ảnh cũ và ảnh Cloudinary.

    - URL Cloudinary: trả về trực tiếp.
    - Đường dẫn ảnh cũ: sử dụng static/uploads.
    - Không có ảnh: trả về ảnh mặc định.
    """

    if not image:
        return url_for(
            "static",
            filename="images/no-image.png"
        )

    image = str(image).strip()

    # Ảnh lưu trên Cloudinary hoặc URL bên ngoài
    if image.startswith(("https://", "http://")):
        return image

    # Ảnh cũ lưu trong static/uploads
    if image.startswith("static/"):
        image = image.replace("static/", "", 1)

    if image.startswith("uploads/"):
        return url_for("static", filename=image)

    # Trường hợp database chỉ lưu tên file
    return url_for(
        "static",
        filename="uploads/" + image
    )
