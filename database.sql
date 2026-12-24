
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
