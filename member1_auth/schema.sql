-- Script tạo bảng user cho luồng đăng nhập của member1_auth.
-- Chạy trong database mà ứng dụng đang dùng (giá trị DATABASE_URL trong .env).
-- Cấu trúc này khớp với models.User (bảng [user], cột active) và
-- member1_auth/user_repository.py.

IF OBJECT_ID(N'dbo.[user]', N'U') IS NULL
BEGIN
    CREATE TABLE [user] (
        id INT IDENTITY(1,1) PRIMARY KEY,
        username NVARCHAR(50) NOT NULL UNIQUE,
        password_hash NVARCHAR(255) NOT NULL,
        full_name NVARCHAR(100) NOT NULL,
        role NVARCHAR(20) NOT NULL DEFAULT N'staff',
        active BIT NOT NULL DEFAULT 1
    );
END;
GO

-- Tài khoản admin mẫu: sinh password_hash bằng lệnh sau rồi thay vào dưới.
-- python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('Admin@123'))"
-- INSERT INTO [user] (username, password_hash, full_name, role, active)
-- VALUES (N'admin', N'<password_hash>', N'Admin', N'admin', 1);
