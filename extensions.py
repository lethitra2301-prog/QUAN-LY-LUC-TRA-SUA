
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# Khởi tạo đối tượng quản lý database
db = SQLAlchemy()

# Khởi tạo đối tượng quản lý đăng nhập
login_manager = LoginManager()

# Thiết lập trang đăng nhập
login_manager.login_view = "auth.login"

# Thông báo khi người dùng chưa đăng nhập
login_manager.login_message = "Vui lòng đăng nhập để tiếp tục."

# Ngôn ngữ thông báo
login_manager.login_message_category = "warning"

