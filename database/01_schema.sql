/* База данных ShoeStore: магазин ООО «Обувь».
   Все таблицы приведены к третьей нормальной форме. */
IF DB_ID(N'ShoeStore') IS NULL
    CREATE DATABASE ShoeStore COLLATE Cyrillic_General_CI_AS;
GO
USE ShoeStore;
GO

/* ---------- Справочники ---------- */
CREATE TABLE roles (
    id   INT          NOT NULL CONSTRAINT PK_roles PRIMARY KEY,
    name NVARCHAR(50) NOT NULL CONSTRAINT UQ_roles_name UNIQUE
);

CREATE TABLE category (
    id   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_category PRIMARY KEY,
    name NVARCHAR(50)      NOT NULL CONSTRAINT UQ_category_name UNIQUE
);

CREATE TABLE producer (
    id   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_producer PRIMARY KEY,
    name NVARCHAR(100)     NOT NULL CONSTRAINT UQ_producer_name UNIQUE
);

CREATE TABLE supplier (
    id   INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_supplier PRIMARY KEY,
    name NVARCHAR(100)     NOT NULL CONSTRAINT UQ_supplier_name UNIQUE
);

CREATE TABLE units (
    id    INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_units PRIMARY KEY,
    value NVARCHAR(20)      NOT NULL CONSTRAINT UQ_units_value UNIQUE
);

CREATE TABLE status (
    id   INT          NOT NULL CONSTRAINT PK_status PRIMARY KEY,
    name NVARCHAR(50) NOT NULL CONSTRAINT UQ_status_name UNIQUE
);

CREATE TABLE delivery_points (
    id      INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_delivery_points PRIMARY KEY,
    address NVARCHAR(200)     NOT NULL CONSTRAINT UQ_delivery_points_address UNIQUE
);

/* ---------- Основные таблицы ---------- */
CREATE TABLE users (
    id         INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_users PRIMARY KEY,
    role_id    INT           NOT NULL CONSTRAINT FK_users_roles REFERENCES roles(id),
    surname    NVARCHAR(50)  NOT NULL,
    name       NVARCHAR(50)  NOT NULL,
    patronymic NVARCHAR(50)  NULL,
    login      NVARCHAR(100) NOT NULL CONSTRAINT UQ_users_login UNIQUE,
    pass_hash  CHAR(60)      NOT NULL            -- bcrypt, открытый пароль не хранится
);

CREATE TABLE products (
    id          INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_products PRIMARY KEY,
    article     NVARCHAR(20)   NOT NULL CONSTRAINT UQ_products_article UNIQUE,
    name        NVARCHAR(100)  NOT NULL,
    unit_id     INT            NOT NULL CONSTRAINT FK_products_units    REFERENCES units(id),
    price       DECIMAL(10,2)  NOT NULL CONSTRAINT CK_products_price    CHECK (price >= 0),
    supplier_id INT            NOT NULL CONSTRAINT FK_products_supplier REFERENCES supplier(id),
    producer_id INT            NOT NULL CONSTRAINT FK_products_producer REFERENCES producer(id),
    category_id INT            NOT NULL CONSTRAINT FK_products_category REFERENCES category(id),
    discount    TINYINT        NOT NULL CONSTRAINT DF_products_discount DEFAULT 0
                                        CONSTRAINT CK_products_discount CHECK (discount <= 100),
    amount      INT            NOT NULL CONSTRAINT CK_products_amount   CHECK (amount >= 0),
    description NVARCHAR(500)  NULL,
    image       NVARCHAR(100)  NULL
);

CREATE TABLE orders (
    order_number  INT IDENTITY(1,1) NOT NULL CONSTRAINT PK_orders PRIMARY KEY,
    order_date    DATE NOT NULL,
    delivery_date DATE NOT NULL,
    dp_id         INT  NOT NULL CONSTRAINT FK_orders_delivery_points REFERENCES delivery_points(id),
    client_id     INT  NOT NULL CONSTRAINT FK_orders_users  REFERENCES users(id),
    code          INT  NOT NULL,
    status_id     INT  NOT NULL CONSTRAINT FK_orders_status REFERENCES status(id),
    CONSTRAINT CK_orders_dates CHECK (delivery_date >= order_date)
);

CREATE TABLE order_items (
    order_number INT NOT NULL CONSTRAINT FK_order_items_orders
                     REFERENCES orders(order_number) ON DELETE CASCADE,
    product_id   INT NOT NULL CONSTRAINT FK_order_items_products REFERENCES products(id),
    amount       INT NOT NULL CONSTRAINT CK_order_items_amount CHECK (amount > 0),
    CONSTRAINT PK_order_items PRIMARY KEY (order_number, product_id)
);
GO

/* ---------- Индексы для фильтров и соединений ---------- */
CREATE INDEX IX_products_supplier    ON products(supplier_id);
CREATE INDEX IX_products_category    ON products(category_id);
CREATE INDEX IX_orders_client        ON orders(client_id);
CREATE INDEX IX_orders_status        ON orders(status_id);
CREATE INDEX IX_order_items_product  ON order_items(product_id);
GO
