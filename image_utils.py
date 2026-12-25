
from flask import url_for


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
