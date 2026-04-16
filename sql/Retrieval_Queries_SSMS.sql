-- ============================================================
-- RETRIEVAL QUERIES - SQL Server Management Studio (SSMS)
-- Laundry Management System
-- 34 Queries: WHERE, JOIN, SET, Aggregate, GROUP BY, Advanced
-- ============================================================

use Laundry_Management;
-- ============================================================
-- SECTION 1: Basic WHERE Clause (Queries 1-6)
-- ============================================================

-- Query 1: Retrieve laundry services with price greater than ₹100 per item
SELECT * 
FROM Laundry_Service 
WHERE price_per_item > 100;

-- Query 2: Retrieve customers whose phone number starts with '+91 98'
SELECT * 
FROM Customer 
WHERE phone LIKE '+91 98%';

-- Query 3: Retrieve orders placed in the last 30 days
SELECT * 
FROM Laundry_Order 
WHERE created_at >= DATEADD(DAY, -30, GETDATE());

-- Query 4: Retrieve orders with total amount greater than ₹1000
SELECT * 
FROM Laundry_Order 
WHERE total_amount > 1000
ORDER BY total_amount DESC;

-- Query 5: Retrieve employees with salary greater than ₹20000
SELECT * 
FROM Employee 
WHERE salary > 20000;

-- Query 6: Retrieve all cancelled orders
SELECT o.* 
FROM Laundry_Order o
JOIN Order_Status os ON o.order_status_id = os.order_status_id
WHERE os.status_name = 'CANCELLED';


-- ============================================================
-- SECTION 2: JOIN Operations (Queries 7-12)
-- ============================================================

-- Query 7: Retrieve customer details along with their order and delivery information
SELECT 
    c.customer_name, 
    c.phone, 
    o.order_id,
    o.total_amount, 
    do2.option_name AS delivery_type,
    os.status_name AS order_status,
    o.created_at AS order_date
FROM Customer c
JOIN Laundry_Order o ON c.customer_id = o.customer_id
JOIN Delivery_Option do2 ON o.delivery_option_id = do2.delivery_option_id
JOIN Order_Status os ON o.order_status_id = os.order_status_id
ORDER BY o.created_at DESC;

-- Query 8: Retrieve order items with full service, garment, and status details
SELECT 
    o.order_id,
    ls.service_name,
    sc.category_name AS service_category,
    gt.garment_name,
    oi.quantity,
    oi.unit_price,
    (oi.quantity * oi.unit_price) AS line_total,
    ist.status_name AS item_status
FROM Order_Item oi
JOIN Laundry_Order o ON oi.order_id = o.order_id
JOIN Laundry_Service ls ON oi.service_id = ls.service_id
JOIN Service_Category sc ON ls.category_id = sc.category_id
JOIN Garment_Type gt ON oi.garment_type_id = gt.garment_type_id
JOIN Item_Status ist ON oi.item_status_id = ist.item_status_id;

-- Query 9: Retrieve payment details with customer name and payment method
SELECT 
    p.payment_id,
    c.customer_name,
    o.order_id,
    pm.method_name AS payment_mode,
    p.amount,
    p.payment_status,
    p.payment_date
FROM Payment p
JOIN Laundry_Order o ON p.order_id = o.order_id
JOIN Customer c ON o.customer_id = c.customer_id
JOIN Payment_Method pm ON p.payment_method_id = pm.payment_method_id;

-- Query 10: Retrieve account transactions with customer and transaction type details
SELECT 
    c.customer_name,
    att.type_name AS transaction_type,
    at2.amount,
    at2.balance_after,
    at2.reference_note,
    at2.created_at
FROM Account_Transaction at2
JOIN Customer c ON at2.customer_id = c.customer_id
JOIN Account_Transaction_Type att ON at2.transaction_type_id = att.transaction_type_id
ORDER BY at2.created_at DESC;

-- Query 11: Retrieve clothing status history with employee and item details
SELECT 
    csh.history_id,
    o.order_id,
    gt.garment_name,
    ls.service_name,
    ist.status_name AS status_changed_to,
    e.employee_name AS handled_by,
    csh.note,
    csh.created_at
FROM Clothing_Status_History csh
JOIN Order_Item oi ON csh.order_item_id = oi.order_item_id
JOIN Laundry_Order o ON oi.order_id = o.order_id
JOIN Garment_Type gt ON oi.garment_type_id = gt.garment_type_id
JOIN Laundry_Service ls ON oi.service_id = ls.service_id
JOIN Item_Status ist ON csh.item_status_id = ist.item_status_id
LEFT JOIN Employee e ON csh.employee_id = e.employee_id;

-- Query 12: Retrieve employees with the number of status updates they processed
SELECT 
    e.employee_name,
    e.phone,
    COUNT(csh.history_id) AS Total_Status_Updates
FROM Employee e
JOIN Clothing_Status_History csh ON e.employee_id = csh.employee_id
GROUP BY e.employee_name, e.phone
ORDER BY Total_Status_Updates DESC;


-- ============================================================
-- SECTION 3: Set Operations (Queries 13-18)
-- ============================================================

-- Query 13: Retrieve customers who placed orders AND also topped up their wallet (INTERSECT)
SELECT customer_id FROM Laundry_Order
INTERSECT
SELECT at2.customer_id FROM Account_Transaction at2
JOIN Account_Transaction_Type att ON at2.transaction_type_id = att.transaction_type_id
WHERE att.type_name = 'TOP_UP';

-- Query 14: Retrieve customers who have NEVER placed any order
SELECT * FROM Customer
WHERE customer_id NOT IN (
    SELECT DISTINCT customer_id FROM Laundry_Order
);

-- Query 15: Retrieve all distinct payment methods used in payments (UNION with delivery options for reporting)
SELECT pm.method_name AS name, 'Payment Method' AS type 
FROM Payment p
JOIN Payment_Method pm ON p.payment_method_id = pm.payment_method_id
UNION
SELECT do2.option_name AS name, 'Delivery Option' AS type 
FROM Laundry_Order o
JOIN Delivery_Option do2 ON o.delivery_option_id = do2.delivery_option_id;

-- Query 16: Retrieve customers who topped up wallet but never placed an order (EXCEPT)
SELECT DISTINCT customer_id FROM Account_Transaction
EXCEPT
SELECT DISTINCT customer_id FROM Laundry_Order;

-- Query 17: Retrieve all customer names across different roles (UNION ALL)
SELECT ul.username, ur.role_name FROM User_Login ul
JOIN User_Role ur ON ul.role_id = ur.role_id WHERE ur.role_name = 'ADMIN'
UNION ALL
SELECT ul.username, ur.role_name FROM User_Login ul
JOIN User_Role ur ON ul.role_id = ur.role_id WHERE ur.role_name = 'MANAGER'
UNION ALL
SELECT ul.username, ur.role_name FROM User_Login ul
JOIN User_Role ur ON ul.role_id = ur.role_id WHERE ur.role_name = 'CUSTOMER';

-- Query 18: Retrieve orders that are either cancelled or have high value > ₹2000
SELECT order_id, total_amount, 'CANCELLED' AS flag 
FROM Laundry_Order WHERE order_status_id = (SELECT order_status_id FROM Order_Status WHERE status_name = 'CANCELLED')
UNION
SELECT order_id, total_amount, 'HIGH_VALUE' AS flag 
FROM Laundry_Order WHERE total_amount > 2000 
    AND order_status_id <> (SELECT order_status_id FROM Order_Status WHERE status_name = 'CANCELLED');


-- ============================================================
-- SECTION 4: Aggregate Functions (Queries 19-24)
-- ============================================================

-- Query 19: Calculate total revenue from all delivered orders
SELECT SUM(total_amount) AS Total_Revenue 
FROM Laundry_Order 
WHERE order_status_id = (SELECT order_status_id FROM Order_Status WHERE status_name = 'DELIVERED');

-- Query 20: Find average order value across all orders
SELECT AVG(total_amount) AS Average_Order_Value 
FROM Laundry_Order;

-- Query 21: Find the maximum single order amount
SELECT MAX(total_amount) AS Maximum_Order_Amount 
FROM Laundry_Order;

-- Query 22: Find the minimum wallet balance across all customer accounts
SELECT MIN(current_balance) AS Minimum_Wallet_Balance 
FROM Customer_Account;

-- Query 23: Count total number of orders placed
SELECT COUNT(*) AS Total_Orders 
FROM Laundry_Order;

-- Query 24: Calculate total number of garment items processed
SELECT SUM(quantity) AS Total_Garments_Processed 
FROM Order_Item;


-- ============================================================
-- SECTION 5: GROUP BY and HAVING Clause (Queries 25-30)
-- ============================================================

-- Query 25: Group orders by delivery option and count
SELECT 
    do2.option_name AS delivery_type, 
    COUNT(*) AS Number_of_Orders,
    SUM(o.total_amount) AS Total_Revenue
FROM Laundry_Order o
JOIN Delivery_Option do2 ON o.delivery_option_id = do2.delivery_option_id
GROUP BY do2.option_name
ORDER BY Number_of_Orders DESC;

-- Query 26: Group order items by garment type and calculate total quantity
SELECT 
    gt.garment_name, 
    COUNT(oi.order_item_id) AS Total_Line_Items,
    SUM(oi.quantity) AS Total_Quantity,
    AVG(oi.unit_price) AS Avg_Price
FROM Order_Item oi
JOIN Garment_Type gt ON oi.garment_type_id = gt.garment_type_id
GROUP BY gt.garment_name
ORDER BY Total_Quantity DESC;

-- Query 27: Show only service categories with average price greater than ₹80 (HAVING)
SELECT 
    sc.category_name, 
    AVG(ls.price_per_item) AS Average_Price
FROM Laundry_Service ls
JOIN Service_Category sc ON ls.category_id = sc.category_id
GROUP BY sc.category_name
HAVING AVG(ls.price_per_item) > 80;

-- Query 28: High-value customers who spent more than ₹10,000 total
SELECT 
    c.customer_name,
    c.phone,
    COUNT(o.order_id) AS Total_Orders,
    SUM(o.total_amount) AS Total_Spent
FROM Customer c
JOIN Laundry_Order o ON c.customer_id = o.customer_id
GROUP BY c.customer_name, c.phone
HAVING SUM(o.total_amount) > 10000
ORDER BY Total_Spent DESC;

-- Query 29: Orders grouped by status with count and average value
SELECT 
    os.status_name AS Order_Status,
    COUNT(*) AS Order_Count,
    AVG(o.total_amount) AS Avg_Order_Value,
    SUM(o.total_amount) AS Total_Value
FROM Laundry_Order o
JOIN Order_Status os ON o.order_status_id = os.order_status_id
GROUP BY os.status_name
ORDER BY Order_Count DESC;

-- Query 30: Payment method usage with average payment amount (HAVING count >= 100)
SELECT 
    pm.method_name AS Payment_Mode,
    COUNT(p.payment_id) AS Total_Payments,
    AVG(p.amount) AS Avg_Payment,
    SUM(p.amount) AS Total_Collected
FROM Payment p
JOIN Payment_Method pm ON p.payment_method_id = pm.payment_method_id
GROUP BY pm.method_name
HAVING COUNT(p.payment_id) >= 100
ORDER BY Total_Collected DESC;


-- ============================================================
-- SECTION 6: Advanced Queries - Bonus (Queries 31-34)
-- ============================================================

-- Query 31: Revenue by Service Category with Percentage (CTE)
WITH CategoryRevenue AS (
    SELECT 
        sc.category_name, 
        SUM(oi.quantity * oi.unit_price) AS Category_Revenue
    FROM Order_Item oi
    JOIN Laundry_Service ls ON oi.service_id = ls.service_id
    JOIN Service_Category sc ON ls.category_id = sc.category_id
    GROUP BY sc.category_name
)
SELECT 
    category_name, 
    Category_Revenue,
    CAST(Category_Revenue * 100.0 / (SELECT SUM(Category_Revenue) 
        FROM CategoryRevenue) AS DECIMAL(5,2)) AS Percentage_of_Total
FROM CategoryRevenue 
ORDER BY Category_Revenue DESC;

-- Query 32: Monthly Order Trend (Time-series analysis)
SELECT 
    YEAR(created_at) AS Year, 
    MONTH(created_at) AS Month,
    DATENAME(MONTH, created_at) AS Month_Name,
    COUNT(*) AS Total_Orders, 
    SUM(total_amount) AS Total_Revenue,
    AVG(total_amount) AS Average_Order_Value
FROM Laundry_Order
GROUP BY YEAR(created_at), MONTH(created_at), DATENAME(MONTH, created_at)
ORDER BY Year, Month;

-- Query 33: Top 5 Most Popular Services by quantity ordered
SELECT TOP 5 
    ls.service_name,
    sc.category_name,
    SUM(oi.quantity) AS Total_Units,
    SUM(oi.quantity * oi.unit_price) AS Total_Revenue,
    COUNT(DISTINCT oi.order_id) AS Orders_Containing_Service
FROM Order_Item oi
JOIN Laundry_Service ls ON oi.service_id = ls.service_id
JOIN Service_Category sc ON ls.category_id = sc.category_id
GROUP BY ls.service_name, sc.category_name
ORDER BY Total_Units DESC;

-- Query 34: Customer Lifetime Value - Top 10 customers
SELECT TOP 10 
    c.customer_name, 
    c.phone,
    ca.current_balance AS Wallet_Balance,
    COUNT(o.order_id) AS Total_Orders, 
    SUM(o.total_amount) AS Total_Spent,
    AVG(o.total_amount) AS Avg_Order_Value,
    MIN(o.created_at) AS First_Order_Date,
    MAX(o.created_at) AS Last_Order_Date
FROM Customer c
JOIN Laundry_Order o ON c.customer_id = o.customer_id
JOIN Customer_Account ca ON c.customer_id = ca.customer_id
GROUP BY c.customer_name, c.phone, ca.current_balance
ORDER BY Total_Spent DESC;

-- ============================================================
-- END OF RETRIEVAL QUERIES
-- ============================================================
