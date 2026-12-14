# Учёт запчастей в автомагазине — PostgreSQL + Flask

## 1. Подключение к базе
- host: localhost
- port: 5432
- база: autoshop
- пользователь: postgres
- пароль: pupu

## 2. Создание таблиц
Выполнить файл schema.sql:

psql -h localhost -U postgres -d postgres -f schema.sql

или в pgAdmin: выполнить часть 1 на базе postgres, затем подключиться к autoshop и выполнить остальное.

## 3. Запуск приложения
1. Установить зависимости: pip install -r requirements.txt
2. Запустить: python app.py
3. Открыть в браузере: http://127.0.0.1:5000