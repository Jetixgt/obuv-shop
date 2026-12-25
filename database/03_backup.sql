/* Полная резервная копия базы с проверкой контрольных сумм.
   Файл создаётся в каталоге резервных копий экземпляра SQL Server. */
BACKUP DATABASE ShoeStore
    TO DISK = N'ShoeStore.bak'
    WITH INIT, CHECKSUM, NAME = N'ShoeStore: полная копия';
RESTORE VERIFYONLY FROM DISK = N'ShoeStore.bak' WITH CHECKSUM;
GO
