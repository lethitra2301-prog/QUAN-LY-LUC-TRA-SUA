
import os
from dotenv import load_dotenv

# Đọc thông tin cấu hình từ file .env
load_dotenv()


class Config:
    # Khóa bảo mật cho Flask
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "dev-secret-key-change-before-deployment"
    )

    # Đường dẫn kết nối SQL Server
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL"
    )

    # Tắt chế độ theo dõi thay đổi dữ liệu
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Hiển thị lỗi chi tiết khi phát triển
    DEBUG = os.getenv("FLASK_DEBUG", "False").lower() == "true"
