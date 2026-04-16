USE Laundry_Management;
GO
SELECT 'User_Role separates roles from User_Login; Customer and Employee store profile facts for each user type.' AS design_note;
SELECT 'Service_Category, Laundry_Service, Garment_Type, Delivery_Option, Order_Status, Item_Status, Payment_Method, and Account_Transaction_Type remove repeating text groups and lookup dependencies.' AS design_note;
SELECT 'Laundry_Order stores order header facts; Order_Item stores line item facts; Clothing_Status_History stores status history facts about each clothing item.' AS design_note;
SELECT 'Customer_Account stores the latest user balance; Account_Transaction stores the full balance ledger used for audit and real-time balance display.' AS design_note;
SELECT 'Every non-key attribute depends on the whole key and not on another non-key attribute, satisfying 3NF for the project tables.' AS design_note;
GO
