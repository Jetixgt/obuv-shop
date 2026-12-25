/* Защита базы: приложение работает под отдельным логином с минимальными правами.
   Пароль передаётся параметром:  sqlcmd ... -v AppPassword="..." -i 02_security.sql */
USE master;
GO
IF SUSER_ID(N'obuv_app') IS NULL
    CREATE LOGIN obuv_app WITH PASSWORD = N'$(AppPassword)', CHECK_POLICY = ON, DEFAULT_DATABASE = ShoeStore;
GO
USE ShoeStore;
GO
IF USER_ID(N'obuv_app') IS NULL  CREATE USER obuv_app FOR LOGIN obuv_app;
IF DATABASE_PRINCIPAL_ID(N'app_role') IS NULL  CREATE ROLE app_role;
ALTER ROLE app_role ADD MEMBER obuv_app;
GO

-- справочники и пользователи: только чтение
GRANT SELECT ON roles           TO app_role;
GRANT SELECT ON users           TO app_role;
GRANT SELECT ON category        TO app_role;
GRANT SELECT ON producer        TO app_role;
GRANT SELECT ON supplier        TO app_role;
GRANT SELECT ON units           TO app_role;
GRANT SELECT ON status          TO app_role;
GRANT SELECT ON delivery_points TO app_role;

-- товары и заказы: чтение и изменение данных, без права менять структуру таблиц
GRANT SELECT, INSERT, UPDATE, DELETE ON products    TO app_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON orders      TO app_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON order_items TO app_role;
GO
