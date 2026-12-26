# member1_auth – module xác thực và phân quyền
# Blueprint: auth_bp (tên blueprint: "member1_auth")
# Đăng ký trong app.py: app.register_blueprint(auth_bp)

from .routes import auth_bp

__all__ = ["auth_bp"]
