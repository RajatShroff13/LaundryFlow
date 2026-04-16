
USE Laundry_Management;
GO

IF NOT EXISTS (SELECT 1 FROM User_Role WHERE role_name = 'ADMIN')
BEGIN
    INSERT INTO User_Role (role_name)
    VALUES ('ADMIN');
END
GO

DECLARE @AdminRoleId INT;
SELECT @AdminRoleId = role_id
FROM User_Role
WHERE role_name = 'ADMIN';

IF NOT EXISTS (SELECT 1 FROM User_Login WHERE username = 'admin')
BEGIN
    INSERT INTO User_Login (username, password_hash, role_id, is_active)
    VALUES (
        'admin',
        '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
        @AdminRoleId,
        1
    );
END
ELSE
BEGIN
    UPDATE User_Login
    SET password_hash = '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9',
        role_id = @AdminRoleId,
        is_active = 1
    WHERE username = 'admin';
END
GO
USE Laundry_Management;
GO

IF NOT EXISTS (
    SELECT 1
    FROM Employee e
    JOIN User_Login u ON e.user_id = u.user_id
    WHERE u.username = 'admin'
)
BEGIN
    INSERT INTO Employee (user_id, employee_name, phone, salary)
    SELECT user_id, 'System Admin', '9000000001', 65000.00
    FROM User_Login
    WHERE username = 'admin';
END
GO