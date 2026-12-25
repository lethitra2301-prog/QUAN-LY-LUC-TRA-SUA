
IF DB_ID(N'QuanLucTraSua') IS NULL
BEGIN
    CREATE DATABASE QuanLucTraSua;
END
GO

USE QuanLucTraSua;
GO

-- 1. Bảng user
IF OBJECT_ID('dbo.[user]', 'U') IS NULL
BEGIN
    CREATE TABLE [user] (
        id INT IDENTITY(1,1) PRIMARY KEY,
        username VARCHAR(50) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        full_name NVARCHAR(120) NOT NULL,
        role VARCHAR(20) NOT NULL,
        active BIT NOT NULL
    );
END
GO

-- 2. Bảng product
IF OBJECT_ID('dbo.product', 'U') IS NULL
BEGIN
    CREATE TABLE product (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(120) NOT NULL,
        category NVARCHAR(80) NOT NULL,
        price INT NOT NULL,
        description NVARCHAR(255) NULL,
        active BIT NOT NULL,
        image_filename VARCHAR(255) NULL
    );
END
GO

IF COL_LENGTH('dbo.product', 'image_filename') IS NULL
BEGIN
    ALTER TABLE dbo.product
    ADD image_filename VARCHAR(255) NULL;
END
GO

-- 3. Bảng customer
IF OBJECT_ID('dbo.customer', 'U') IS NULL
BEGIN
    CREATE TABLE customer (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(120) NOT NULL,
        phone VARCHAR(20) NULL UNIQUE,
        email VARCHAR(120) NULL,
        address NVARCHAR(255) NULL
    );
END
GO

-- 4. Bảng employee
IF OBJECT_ID('dbo.employee', 'U') IS NULL
BEGIN
    CREATE TABLE employee (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(120) NOT NULL,
        phone VARCHAR(20) NULL,
        position NVARCHAR(80) NULL,
        salary INT NULL,
        active BIT NOT NULL
    );
END
GO

-- 5. Bảng ingredient
IF OBJECT_ID('dbo.ingredient', 'U') IS NULL
BEGIN
    CREATE TABLE ingredient (
        id INT IDENTITY(1,1) PRIMARY KEY,
        name NVARCHAR(120) NOT NULL,
        unit NVARCHAR(30) NOT NULL,
        quantity FLOAT NOT NULL,
        min_quantity FLOAT NOT NULL
    );
END
GO

-- 6. Bảng stock_movement
IF OBJECT_ID('dbo.stock_movement', 'U') IS NULL
BEGIN
    CREATE TABLE stock_movement (
        id INT IDENTITY(1,1) PRIMARY KEY,
        ingredient_id INT NOT NULL,
        movement_type VARCHAR(10) NOT NULL,
        quantity FLOAT NOT NULL,
        note NVARCHAR(255) NULL,
        created_at DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT FK_stock_movement_ingredient
            FOREIGN KEY (ingredient_id)
            REFERENCES ingredient(id)
    );
END
GO

-- 7. Bảng order
IF OBJECT_ID('dbo.[order]', 'U') IS NULL
BEGIN
    CREATE TABLE [order] (
        id INT IDENTITY(1,1) PRIMARY KEY,
        customer_id INT NULL,
        employee_id INT NULL,
        total INT NOT NULL,
        status NVARCHAR(30) NOT NULL,
        created_at DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT FK_order_customer
            FOREIGN KEY (customer_id) REFERENCES customer(id),
        CONSTRAINT FK_order_employee
            FOREIGN KEY (employee_id) REFERENCES employee(id)
    );
END
GO

-- 8. Bảng order_item
IF OBJECT_ID('dbo.order_item', 'U') IS NULL
BEGIN
    CREATE TABLE order_item (
        id INT IDENTITY(1,1) PRIMARY KEY,
        order_id INT NOT NULL,
        product_id INT NOT NULL,
        quantity INT NOT NULL,
        unit_price INT NOT NULL,
        CONSTRAINT FK_order_item_order
            FOREIGN KEY (order_id) REFERENCES [order](id),
        CONSTRAINT FK_order_item_product
            FOREIGN KEY (product_id) REFERENCES product(id)
    );
END
GO

-- 9. Bảng invoice
IF OBJECT_ID('dbo.invoice', 'U') IS NULL
BEGIN
    CREATE TABLE invoice (
        id INT IDENTITY(1,1) PRIMARY KEY,
        invoice_code VARCHAR(20) NOT NULL UNIQUE,
        order_id INT NOT NULL UNIQUE,
        subtotal INT NOT NULL,
        discount_amount INT NOT NULL DEFAULT 0,
        total_amount INT NOT NULL,
        payment_method VARCHAR(20) NOT NULL,
        payment_status VARCHAR(20) NOT NULL DEFAULT 'unpaid',
        issued_at DATETIME NOT NULL DEFAULT GETDATE(),
        paid_at DATETIME NULL,
        note NVARCHAR(255) NULL,
        CONSTRAINT FK_invoice_order
            FOREIGN KEY (order_id) REFERENCES [order](id)
    );
END
GO


-- Bổ sung size, topping và combo cho product (member2)
IF OBJECT_ID(N'dbo.product_size', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.product_size (
        id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        product_id INT NOT NULL,
        name NVARCHAR(40) NOT NULL,
        price INT NOT NULL CONSTRAINT DF_product_size_price DEFAULT 0,
        active BIT NOT NULL CONSTRAINT DF_product_size_active DEFAULT 1,
        CONSTRAINT FK_product_size_product
            FOREIGN KEY (product_id) REFERENCES dbo.product(id)
    );
    CREATE INDEX IX_product_size_product_id ON dbo.product_size(product_id);
END;

IF OBJECT_ID(N'dbo.topping', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.topping (
        id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        name NVARCHAR(100) NOT NULL,
        price INT NOT NULL CONSTRAINT DF_topping_price DEFAULT 0,
        image_filename NVARCHAR(255) NULL,
        active BIT NOT NULL CONSTRAINT DF_topping_active DEFAULT 1
    );
END;

IF OBJECT_ID(N'dbo.product_topping', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.product_topping (
        id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        product_id INT NOT NULL,
        topping_id INT NOT NULL,
        CONSTRAINT FK_product_topping_product
            FOREIGN KEY (product_id) REFERENCES dbo.product(id),
        CONSTRAINT FK_product_topping_topping
            FOREIGN KEY (topping_id) REFERENCES dbo.topping(id),
        CONSTRAINT UQ_product_topping UNIQUE(product_id, topping_id)
    );
    CREATE INDEX IX_product_topping_product_id ON dbo.product_topping(product_id);
END;

IF OBJECT_ID(N'dbo.product_combo', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.product_combo (
        id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        name NVARCHAR(120) NOT NULL,
        description NVARCHAR(255) NULL,
        price INT NOT NULL CONSTRAINT DF_product_combo_price DEFAULT 0,
        image_filename NVARCHAR(255) NULL,
        active BIT NOT NULL CONSTRAINT DF_product_combo_active DEFAULT 1,
        created_at DATETIME2 NOT NULL CONSTRAINT DF_product_combo_created DEFAULT GETUTCDATE()
    );
END;

IF OBJECT_ID(N'dbo.combo_item', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.combo_item (
        id INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
        combo_id INT NOT NULL,
        product_id INT NOT NULL,
        quantity INT NOT NULL CONSTRAINT DF_combo_item_quantity DEFAULT 1,
        CONSTRAINT FK_combo_item_combo
            FOREIGN KEY (combo_id) REFERENCES dbo.product_combo(id),
        CONSTRAINT FK_combo_item_product
            FOREIGN KEY (product_id) REFERENCES dbo.product(id)
    );
    CREATE INDEX IX_combo_item_combo_id ON dbo.combo_item(combo_id);
END;

-- 10. Bảng import_slip
IF OBJECT_ID('dbo.import_slip', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.import_slip (
        id INT IDENTITY(1,1) PRIMARY KEY,
        slip_code VARCHAR(30) NOT NULL UNIQUE,
        total_amount DECIMAL(15,2) NOT NULL DEFAULT 0,
        note NVARCHAR(255) NULL,
        created_at DATETIME NOT NULL DEFAULT GETDATE()
    );
END
GO

-- 11. Bảng import_slip_detail
IF OBJECT_ID('dbo.import_slip_detail', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.import_slip_detail (
        id INT IDENTITY(1,1) PRIMARY KEY,
        import_slip_id INT NOT NULL,
        ingredient_id INT NOT NULL,
        quantity FLOAT NOT NULL,
        unit_price DECIMAL(15,2) NOT NULL,
        line_total DECIMAL(15,2) NOT NULL,

        CONSTRAINT FK_import_slip_detail_slip
            FOREIGN KEY (import_slip_id)
            REFERENCES dbo.import_slip(id),

        CONSTRAINT FK_import_slip_detail_ingredient
            FOREIGN KEY (ingredient_id)
            REFERENCES dbo.ingredient(id)
    );
END
GO

-- 12. Bảng ingredient_price_history
IF OBJECT_ID('dbo.ingredient_price_history', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.ingredient_price_history (
        id INT IDENTITY(1,1) PRIMARY KEY,
        ingredient_id INT NOT NULL,
        import_slip_id INT NOT NULL,
        unit_price DECIMAL(15,2) NOT NULL,
        created_at DATETIME NOT NULL DEFAULT GETDATE(),

        CONSTRAINT FK_ingredient_price_history_ingredient
            FOREIGN KEY (ingredient_id)
            REFERENCES dbo.ingredient(id),

        CONSTRAINT FK_ingredient_price_history_import_slip
            FOREIGN KEY (import_slip_id)
            REFERENCES dbo.import_slip(id)
    );

-- 13. Bảng lô nguyên liệu và hạn sử dụng
IF OBJECT_ID('dbo.ingredient_batch', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.ingredient_batch (
        id INT IDENTITY(1,1) PRIMARY KEY,
        batch_code VARCHAR(50) NOT NULL UNIQUE,
        ingredient_id INT NOT NULL,
        import_slip_detail_id INT NULL,
        received_quantity FLOAT NOT NULL,
        remaining_quantity FLOAT NOT NULL,
        expiry_date DATE NOT NULL,
        received_at DATETIME NOT NULL DEFAULT GETDATE(),

        CONSTRAINT FK_ingredient_batch_ingredient
            FOREIGN KEY (ingredient_id)
            REFERENCES dbo.ingredient(id),

        CONSTRAINT FK_ingredient_batch_import_detail
            FOREIGN KEY (import_slip_detail_id)
            REFERENCES dbo.import_slip_detail(id)
    );
END
GO

SET XACT_ABORT ON;

BEGIN TRY
    BEGIN TRANSACTION;

    -- 1. Matcha Latte
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Matcha Latte', N'Matcha', 30000, NULL, 1, 'matcha_latte.png');

    -- 2. Trà Đào
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Trà Đào', N'Trà trái cây', 20000, NULL, 1, 'tra_dao.png');

    -- 3. Trà Sữa Hạt Dẻ
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Trà Sữa Hạt Dẻ', N'Trà sữa', 30000, NULL, 1, 'tra_sua_hat_de.png');

    -- 4. Trà Sữa Kem Trứng Dừa Nướng
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Trà Sữa Kem Trứng Dừa Nướng', N'Trà sữa', 35000, NULL, 1, 'tra_sua_kem_trung_dua_nuong.png');

    -- 5. Trà Sữa Truyền Thống
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Trà Sữa Truyền Thống', N'Trà sữa', 25000, NULL, 1, 'tra_sua_truyen_thong.png');

    -- 6. Trà Trái Cây Nhiệt Đới
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Trà Trái Cây Nhiệt Đới', N'Trà trái cây', 23000, NULL, 1, 'tra_trai_cay_nhiet_doi.png');

    -- 7. Trà Vải
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Trà Vải', N'Trà trái cây', 20000, NULL, 1, 'tra_vai.png');

    -- 8. Trà Sữa Khoai Môn
    INSERT INTO dbo.product
        (name, category, price, description, active, image_filename)
    VALUES
        (N'Trà Sữa Khoai Môn', N'Trà sữa', 30000, NULL, 1, 'tra_sua_khoai_mon.png');

    -- Kiểm tra kết quả trước khi hoàn tất
    SELECT
        id,
        name,
        category,
        price,
        image_filename,
        active
    FROM dbo.product
    ORDER BY id;

    COMMIT TRANSACTION;

    PRINT N'Thêm thành công 8 sản phẩm!';

END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    PRINT N'Có lỗi xảy ra. Đã hoàn tác giao dịch.';
    THROW;
END CATCH;
GO
