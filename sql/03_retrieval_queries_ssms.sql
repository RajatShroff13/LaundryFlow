USE Laundry_Management;
GO
SELECT * FROM vw_CustomerBalance ORDER BY current_balance DESC;
GO
SELECT * FROM vw_OrderStatusDetails ORDER BY created_at DESC, order_id DESC;
GO
SELECT c.customer_name, ca.current_balance, COUNT(lo.order_id) AS total_orders, ISNULL(SUM(lo.total_amount), 0) AS total_spent
FROM Customer c
JOIN Customer_Account ca ON c.customer_id = ca.customer_id
LEFT JOIN Laundry_Order lo ON c.customer_id = lo.customer_id
GROUP BY c.customer_name, ca.current_balance
ORDER BY ca.current_balance DESC;
GO
SELECT FORMAT(created_at, 'yyyy-MM') AS revenue_month, COUNT(order_id) AS orders, ISNULL(SUM(total_amount), 0) AS revenue
FROM Laundry_Order
GROUP BY FORMAT(created_at, 'yyyy-MM')
ORDER BY revenue_month;
GO
SELECT do.option_name, COUNT(lo.order_id) AS orders, ISNULL(SUM(lo.delivery_fee), 0) AS express_or_delivery_revenue, ISNULL(SUM(lo.total_amount), 0) AS total_revenue
FROM Laundry_Order lo
JOIN Delivery_Option do ON lo.delivery_option_id = do.delivery_option_id
GROUP BY do.option_name
ORDER BY total_revenue DESC;
GO
SELECT sc.category_name, ISNULL(SUM(oi.quantity * oi.unit_price), 0) AS revenue
FROM Order_Item oi
JOIN Laundry_Service ls ON oi.service_id = ls.service_id
JOIN Service_Category sc ON ls.category_id = sc.category_id
GROUP BY sc.category_name
ORDER BY revenue DESC;
GO
SELECT lo.order_id, c.customer_name, ist.status_name AS clothes_status, COUNT(*) AS item_count
FROM Laundry_Order lo
JOIN Customer c ON lo.customer_id = c.customer_id
JOIN Order_Item oi ON lo.order_id = oi.order_id
JOIN Item_Status ist ON oi.item_status_id = ist.item_status_id
GROUP BY lo.order_id, c.customer_name, ist.status_name
ORDER BY lo.order_id DESC;
GO
