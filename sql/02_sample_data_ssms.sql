USE Laundry_Management;
GO
INSERT INTO User_Role (role_name) VALUES ('ADMIN'), ('MANAGER'), ('CUSTOMER');
INSERT INTO Account_Transaction_Type (type_name) VALUES ('TOP_UP'), ('ORDER_CHARGE'), ('REFUND'), ('ADJUSTMENT');
INSERT INTO Payment_Method (method_name) VALUES ('WALLET'), ('CASH'), ('CARD'), ('UPI');
INSERT INTO Order_Status (status_name, sort_order) VALUES ('PLACED', 1), ('PICKED_UP', 2), ('PROCESSING', 3), ('OUT_FOR_DELIVERY', 4), ('DELIVERED', 5), ('CANCELLED', 6);
INSERT INTO Item_Status (status_name, sort_order) VALUES ('RECEIVED', 1), ('SORTING', 2), ('WASHING', 3), ('DRYING', 4), ('IRONING', 5), ('PACKED', 6), ('READY', 7), ('DELIVERED', 8), ('DAMAGED', 9);
INSERT INTO Service_Category (category_name) VALUES ('Wash'), ('Dry Clean'), ('Ironing'), ('Premium Care'), ('Stain Treatment');
INSERT INTO Garment_Type (garment_name) VALUES ('Shirt'), ('T-Shirt'), ('Trouser'), ('Jeans'), ('Suit'), ('Saree'), ('Dress'), ('Bedsheet'), ('Curtain'), ('Jacket');
INSERT INTO Delivery_Option (option_name, price_adjustment, estimated_hours) VALUES ('STANDARD', 0.00, 72), ('EXPRESS', 150.00, 24);
DECLARE @wash INT = (SELECT category_id FROM Service_Category WHERE category_name='Wash');
DECLARE @dry INT = (SELECT category_id FROM Service_Category WHERE category_name='Dry Clean');
DECLARE @iron INT = (SELECT category_id FROM Service_Category WHERE category_name='Ironing');
DECLARE @premium INT = (SELECT category_id FROM Service_Category WHERE category_name='Premium Care');
DECLARE @stain INT = (SELECT category_id FROM Service_Category WHERE category_name='Stain Treatment');
INSERT INTO Laundry_Service (category_id, service_name, description, price_per_item, estimated_hours) VALUES
(@wash, 'Wash and Fold', 'Regular machine wash, drying, and folding for daily wear.', 65.00, 48),
(@wash, 'Wash and Iron', 'Complete wash with neat steam ironing.', 95.00, 48),
(@dry, 'Dry Cleaning', 'Professional dry cleaning for delicate and formal clothes.', 180.00, 72),
(@iron, 'Steam Ironing', 'Crisp steam ironing for washed garments.', 40.00, 24),
(@premium, 'Premium Fabric Care', 'Gentle care for expensive fabrics and occasion wear.', 260.00, 96),
(@stain, 'Stain Removal', 'Targeted treatment for stains before wash or dry clean.', 120.00, 48);
DECLARE @adminRole INT = (SELECT role_id FROM User_Role WHERE role_name='ADMIN');
DECLARE @managerRole INT = (SELECT role_id FROM User_Role WHERE role_name='MANAGER');
DECLARE @customerRole INT = (SELECT role_id FROM User_Role WHERE role_name='CUSTOMER');
INSERT INTO User_Login (username, password_hash, role_id) VALUES
('admin', '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9', @adminRole),
('manager', '866485796cfa8d7c0cf7111640205b83076433547577511d81f8030ae99ecea5', @managerRole),
('customer', 'b041c0aeb35bb0fa4aa668ca5a920b590196fdaf9a00eb852c9b7f4d123cc6d6', @customerRole),
('sarah', 'dd7f6bfb6e0d8bcd754e97cae4975c07996f00508f8346d649c5814e19c3f9b9', @customerRole);
INSERT INTO Employee (user_id, employee_name, phone, salary) VALUES
((SELECT user_id FROM User_Login WHERE username='admin'), 'System Admin', '9000000001', 65000.00),
((SELECT user_id FROM User_Login WHERE username='manager'), 'Laundry Manager', '9000000002', 45000.00);
INSERT INTO Customer (user_id, customer_name, phone, email, address) VALUES
((SELECT user_id FROM User_Login WHERE username='customer'), 'Aarav Sharma', '9000000101', 'aarav@example.com', '12 Park Street, City Center'),
((SELECT user_id FROM User_Login WHERE username='sarah'), 'Sarah Khan', '9000000102', 'sarah@example.com', '45 Lake View Road');
INSERT INTO Customer_Account (customer_id, current_balance) VALUES
((SELECT customer_id FROM Customer WHERE phone='9000000101'), 2500.00),
((SELECT customer_id FROM Customer WHERE phone='9000000102'), 1800.00);
DECLARE @topup INT = (SELECT transaction_type_id FROM Account_Transaction_Type WHERE type_name='TOP_UP');
INSERT INTO Account_Transaction (customer_id, transaction_type_id, amount, balance_after, reference_note) VALUES
((SELECT customer_id FROM Customer WHERE phone='9000000101'), @topup, 2500.00, 2500.00, 'Sample opening top-up'),
((SELECT customer_id FROM Customer WHERE phone='9000000102'), @topup, 1800.00, 1800.00, 'Sample opening top-up');
GO
