IF DB_ID('Laundry_Management') IS NULL CREATE DATABASE Laundry_Management;
GO
USE Laundry_Management;
GO
IF OBJECT_ID('Clothing_Status_History', 'U') IS NOT NULL DROP TABLE Clothing_Status_History;
IF OBJECT_ID('Payment', 'U') IS NOT NULL DROP TABLE Payment;
IF OBJECT_ID('Order_Item', 'U') IS NOT NULL DROP TABLE Order_Item;
IF OBJECT_ID('Laundry_Order', 'U') IS NOT NULL DROP TABLE Laundry_Order;
IF OBJECT_ID('Account_Transaction', 'U') IS NOT NULL DROP TABLE Account_Transaction;
IF OBJECT_ID('Customer_Account', 'U') IS NOT NULL DROP TABLE Customer_Account;
IF OBJECT_ID('Employee', 'U') IS NOT NULL DROP TABLE Employee;
IF OBJECT_ID('Customer', 'U') IS NOT NULL DROP TABLE Customer;
IF OBJECT_ID('Laundry_Service', 'U') IS NOT NULL DROP TABLE Laundry_Service;
IF OBJECT_ID('Service_Category', 'U') IS NOT NULL DROP TABLE Service_Category;
IF OBJECT_ID('Garment_Type', 'U') IS NOT NULL DROP TABLE Garment_Type;
IF OBJECT_ID('Delivery_Option', 'U') IS NOT NULL DROP TABLE Delivery_Option;
IF OBJECT_ID('Order_Status', 'U') IS NOT NULL DROP TABLE Order_Status;
IF OBJECT_ID('Item_Status', 'U') IS NOT NULL DROP TABLE Item_Status;
IF OBJECT_ID('Payment_Method', 'U') IS NOT NULL DROP TABLE Payment_Method;
IF OBJECT_ID('Account_Transaction_Type', 'U') IS NOT NULL DROP TABLE Account_Transaction_Type;
IF OBJECT_ID('User_Login', 'U') IS NOT NULL DROP TABLE User_Login;
IF OBJECT_ID('User_Role', 'U') IS NOT NULL DROP TABLE User_Role;
GO
CREATE TABLE User_Role (
    role_id INT IDENTITY(1,1) PRIMARY KEY,
    role_name VARCHAR(30) NOT NULL UNIQUE
);
GO
CREATE TABLE User_Login (
    user_id INT IDENTITY(1,1) PRIMARY KEY,
    username VARCHAR(60) NOT NULL UNIQUE,
    password_hash VARCHAR(64) NOT NULL,
    role_id INT NOT NULL,
    is_active BIT NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_UserLogin_Role FOREIGN KEY (role_id) REFERENCES User_Role(role_id)
);
GO
CREATE TABLE Customer (
    customer_id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    customer_name VARCHAR(160) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    email VARCHAR(120) NULL,
    address VARCHAR(500) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_Customer_User FOREIGN KEY (user_id) REFERENCES User_Login(user_id)
);
GO
CREATE TABLE Employee (
    employee_id INT IDENTITY(1,1) PRIMARY KEY,
    user_id INT NOT NULL UNIQUE,
    employee_name VARCHAR(160) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    salary DECIMAL(12,2) NOT NULL DEFAULT 0,
    joined_at DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    CONSTRAINT FK_Employee_User FOREIGN KEY (user_id) REFERENCES User_Login(user_id),
    CONSTRAINT CK_Employee_Salary CHECK (salary >= 0)
);
GO
CREATE TABLE Customer_Account (
    account_id INT IDENTITY(1,1) PRIMARY KEY,
    customer_id INT NOT NULL UNIQUE,
    current_balance DECIMAL(12,2) NOT NULL DEFAULT 0,
    updated_at DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_CustomerAccount_Customer FOREIGN KEY (customer_id) REFERENCES Customer(customer_id),
    CONSTRAINT CK_CustomerAccount_Balance CHECK (current_balance >= 0)
);
GO
CREATE TABLE Account_Transaction_Type (
    transaction_type_id INT IDENTITY(1,1) PRIMARY KEY,
    type_name VARCHAR(40) NOT NULL UNIQUE
);
GO
CREATE TABLE Service_Category (
    category_id INT IDENTITY(1,1) PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE
);
GO
CREATE TABLE Laundry_Service (
    service_id INT IDENTITY(1,1) PRIMARY KEY,
    category_id INT NOT NULL,
    service_name VARCHAR(140) NOT NULL,
    description VARCHAR(500) NULL,
    price_per_item DECIMAL(10,2) NOT NULL,
    estimated_hours INT NOT NULL,
    is_active BIT NOT NULL DEFAULT 1,
    CONSTRAINT FK_LaundryService_Category FOREIGN KEY (category_id) REFERENCES Service_Category(category_id),
    CONSTRAINT UQ_LaundryService UNIQUE (category_id, service_name),
    CONSTRAINT CK_LaundryService_Price CHECK (price_per_item >= 0),
    CONSTRAINT CK_LaundryService_Hours CHECK (estimated_hours > 0)
);
GO
CREATE TABLE Garment_Type (
    garment_type_id INT IDENTITY(1,1) PRIMARY KEY,
    garment_name VARCHAR(100) NOT NULL UNIQUE
);
GO
CREATE TABLE Delivery_Option (
    delivery_option_id INT IDENTITY(1,1) PRIMARY KEY,
    option_name VARCHAR(40) NOT NULL UNIQUE,
    price_adjustment DECIMAL(10,2) NOT NULL DEFAULT 0,
    estimated_hours INT NOT NULL,
    is_active BIT NOT NULL DEFAULT 1,
    CONSTRAINT CK_DeliveryOption_Price CHECK (price_adjustment >= 0),
    CONSTRAINT CK_DeliveryOption_Hours CHECK (estimated_hours > 0)
);
GO
CREATE TABLE Order_Status (
    order_status_id INT IDENTITY(1,1) PRIMARY KEY,
    status_name VARCHAR(40) NOT NULL UNIQUE,
    sort_order INT NOT NULL UNIQUE
);
GO
CREATE TABLE Item_Status (
    item_status_id INT IDENTITY(1,1) PRIMARY KEY,
    status_name VARCHAR(50) NOT NULL UNIQUE,
    sort_order INT NOT NULL UNIQUE
);
GO
CREATE TABLE Payment_Method (
    payment_method_id INT IDENTITY(1,1) PRIMARY KEY,
    method_name VARCHAR(40) NOT NULL UNIQUE
);
GO
CREATE TABLE Laundry_Order (
    order_id INT IDENTITY(1,1) PRIMARY KEY,
    customer_id INT NOT NULL,
    delivery_option_id INT NOT NULL,
    order_status_id INT NOT NULL,
    subtotal_amount DECIMAL(12,2) NOT NULL,
    delivery_fee DECIMAL(10,2) NOT NULL DEFAULT 0,
    total_amount DECIMAL(12,2) NOT NULL,
    pickup_address VARCHAR(500) NOT NULL,
    delivery_address VARCHAR(500) NOT NULL,
    special_instructions VARCHAR(500) NULL,
    created_at DATETIME NOT NULL DEFAULT GETDATE(),
    updated_at DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_LaundryOrder_Customer FOREIGN KEY (customer_id) REFERENCES Customer(customer_id),
    CONSTRAINT FK_LaundryOrder_Delivery FOREIGN KEY (delivery_option_id) REFERENCES Delivery_Option(delivery_option_id),
    CONSTRAINT FK_LaundryOrder_Status FOREIGN KEY (order_status_id) REFERENCES Order_Status(order_status_id),
    CONSTRAINT CK_LaundryOrder_Subtotal CHECK (subtotal_amount >= 0),
    CONSTRAINT CK_LaundryOrder_DeliveryFee CHECK (delivery_fee >= 0),
    CONSTRAINT CK_LaundryOrder_Total CHECK (total_amount >= 0)
);
GO
CREATE TABLE Order_Item (
    order_item_id INT IDENTITY(1,1) PRIMARY KEY,
    order_id INT NOT NULL,
    service_id INT NOT NULL,
    garment_type_id INT NOT NULL,
    quantity INT NOT NULL,
    unit_price DECIMAL(10,2) NOT NULL,
    item_status_id INT NOT NULL,
    item_notes VARCHAR(300) NULL,
    CONSTRAINT FK_OrderItem_Order FOREIGN KEY (order_id) REFERENCES Laundry_Order(order_id),
    CONSTRAINT FK_OrderItem_Service FOREIGN KEY (service_id) REFERENCES Laundry_Service(service_id),
    CONSTRAINT FK_OrderItem_Garment FOREIGN KEY (garment_type_id) REFERENCES Garment_Type(garment_type_id),
    CONSTRAINT FK_OrderItem_Status FOREIGN KEY (item_status_id) REFERENCES Item_Status(item_status_id),
    CONSTRAINT CK_OrderItem_Quantity CHECK (quantity > 0),
    CONSTRAINT CK_OrderItem_UnitPrice CHECK (unit_price >= 0)
);
GO
CREATE TABLE Clothing_Status_History (
    history_id INT IDENTITY(1,1) PRIMARY KEY,
    order_item_id INT NOT NULL,
    item_status_id INT NOT NULL,
    employee_id INT NULL,
    note VARCHAR(300) NULL,
    created_at DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_StatusHistory_OrderItem FOREIGN KEY (order_item_id) REFERENCES Order_Item(order_item_id),
    CONSTRAINT FK_StatusHistory_ItemStatus FOREIGN KEY (item_status_id) REFERENCES Item_Status(item_status_id),
    CONSTRAINT FK_StatusHistory_Employee FOREIGN KEY (employee_id) REFERENCES Employee(employee_id)
);
GO
CREATE TABLE Account_Transaction (
    transaction_id INT IDENTITY(1,1) PRIMARY KEY,
    customer_id INT NOT NULL,
    transaction_type_id INT NOT NULL,
    order_id INT NULL,
    amount DECIMAL(12,2) NOT NULL,
    balance_after DECIMAL(12,2) NOT NULL,
    reference_note VARCHAR(300) NULL,
    created_at DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_AccountTransaction_Customer FOREIGN KEY (customer_id) REFERENCES Customer(customer_id),
    CONSTRAINT FK_AccountTransaction_Type FOREIGN KEY (transaction_type_id) REFERENCES Account_Transaction_Type(transaction_type_id),
    CONSTRAINT FK_AccountTransaction_Order FOREIGN KEY (order_id) REFERENCES Laundry_Order(order_id),
    CONSTRAINT CK_AccountTransaction_BalanceAfter CHECK (balance_after >= 0)
);
GO
CREATE TABLE Payment (
    payment_id INT IDENTITY(1,1) PRIMARY KEY,
    order_id INT NOT NULL,
    payment_method_id INT NOT NULL,
    amount DECIMAL(12,2) NOT NULL,
    payment_status VARCHAR(30) NOT NULL DEFAULT 'PAID',
    payment_date DATETIME NOT NULL DEFAULT GETDATE(),
    CONSTRAINT FK_Payment_Order FOREIGN KEY (order_id) REFERENCES Laundry_Order(order_id),
    CONSTRAINT FK_Payment_Method FOREIGN KEY (payment_method_id) REFERENCES Payment_Method(payment_method_id),
    CONSTRAINT CK_Payment_Amount CHECK (amount > 0),
    CONSTRAINT CK_Payment_Status CHECK (payment_status IN ('PAID', 'PENDING', 'FAILED', 'REFUNDED'))
);
GO
CREATE INDEX IX_UserLogin_Role ON User_Login(role_id);
CREATE INDEX IX_Customer_User ON Customer(user_id);
CREATE INDEX IX_Employee_User ON Employee(user_id);
CREATE INDEX IX_LaundryService_Category ON Laundry_Service(category_id);
CREATE INDEX IX_LaundryOrder_Customer ON Laundry_Order(customer_id);
CREATE INDEX IX_LaundryOrder_Status ON Laundry_Order(order_status_id);
CREATE INDEX IX_OrderItem_Order ON Order_Item(order_id);
CREATE INDEX IX_OrderItem_Status ON Order_Item(item_status_id);
CREATE INDEX IX_AccountTransaction_Customer ON Account_Transaction(customer_id);
GO
IF OBJECT_ID('vw_CustomerBalance', 'V') IS NOT NULL DROP VIEW vw_CustomerBalance;
GO
CREATE VIEW vw_CustomerBalance AS
SELECT c.customer_id, c.customer_name, c.phone, c.email, ca.current_balance, ca.updated_at
FROM Customer c
JOIN Customer_Account ca ON c.customer_id = ca.customer_id;
GO
IF OBJECT_ID('vw_OrderStatusDetails', 'V') IS NOT NULL DROP VIEW vw_OrderStatusDetails;
GO
CREATE VIEW vw_OrderStatusDetails AS
SELECT lo.order_id, c.customer_name, os.status_name AS order_status, do.option_name AS delivery_option,
       oi.order_item_id, gt.garment_name, ls.service_name, ist.status_name AS clothes_status,
       oi.quantity, oi.unit_price, lo.total_amount, lo.created_at
FROM Laundry_Order lo
JOIN Customer c ON lo.customer_id = c.customer_id
JOIN Order_Status os ON lo.order_status_id = os.order_status_id
JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
JOIN Order_Item oi ON lo.order_id = oi.order_id
JOIN Garment_Type gt ON oi.garment_type_id = gt.garment_type_id
JOIN Laundry_Service ls ON oi.service_id = ls.service_id
JOIN Item_Status ist ON oi.item_status_id = ist.item_status_id;
GO
