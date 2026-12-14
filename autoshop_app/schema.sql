-- Создание базы (выполняется в базе postgres)
CREATE DATABASE autoshop TEMPLATE template0 ENCODING 'UTF8';

-- Далее выполняется в базе autoshop
SET client_encoding TO 'UTF8';

-- ДОМЕНЫ
CREATE DOMAIN phone_domain AS varchar(20)
    CHECK (VALUE ~ '^[0-9+\-() ]{5,20}$');
CREATE DOMAIN position_domain AS varchar(30)
    CHECK (VALUE IN ('продавец', 'кладовщик', 'менеджер'));
CREATE DOMAIN positive_int AS integer CHECK (VALUE >= 0);
CREATE DOMAIN positive_price AS numeric(10,2) CHECK (VALUE > 0);

-- ТАБЛИЦЫ
CREATE TABLE suppliers (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(150) NOT NULL,
    phone phone_domain NOT NULL UNIQUE,
    city varchar(80) NOT NULL
);
CREATE TABLE categories (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(100) NOT NULL UNIQUE
);
CREATE TABLE parts (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    article varchar(50) NOT NULL UNIQUE,
    name varchar(200) NOT NULL,
    category_id integer NOT NULL REFERENCES categories (id) ON DELETE RESTRICT,
    price positive_price NOT NULL,
    stock positive_int NOT NULL DEFAULT 0
);
CREATE TABLE customers (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name varchar(150) NOT NULL,
    phone phone_domain NOT NULL UNIQUE
);
CREATE TABLE employees (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name varchar(150) NOT NULL,
    position position_domain NOT NULL
);
CREATE TABLE supplies (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    supplier_id integer NOT NULL REFERENCES suppliers (id) ON DELETE RESTRICT,
    employee_id integer NOT NULL REFERENCES employees (id) ON DELETE RESTRICT,
    supplied_on date NOT NULL DEFAULT CURRENT_DATE
);
CREATE TABLE supply_items (
    supply_id integer NOT NULL REFERENCES supplies (id) ON DELETE CASCADE,
    part_id integer NOT NULL REFERENCES parts (id) ON DELETE RESTRICT,
    quantity positive_int NOT NULL,
    purchase_price positive_price NOT NULL,
    PRIMARY KEY (supply_id, part_id)
);
CREATE TABLE sales (
    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id integer NOT NULL REFERENCES customers (id) ON DELETE RESTRICT,
    employee_id integer NOT NULL REFERENCES employees (id) ON DELETE RESTRICT,
    sold_on date NOT NULL DEFAULT CURRENT_DATE
);
CREATE TABLE sale_items (
    sale_id integer NOT NULL REFERENCES sales (id) ON DELETE CASCADE,
    part_id integer NOT NULL REFERENCES parts (id) ON DELETE RESTRICT,
    quantity positive_int NOT NULL,
    sale_price positive_price NOT NULL,
    PRIMARY KEY (sale_id, part_id)
);

-- ТРИГГЕРЫ
CREATE OR REPLACE FUNCTION trg_supply_item_ins() RETURNS trigger AS $$
BEGIN
    UPDATE parts SET stock = stock + NEW.quantity WHERE id = NEW.part_id;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER supply_item_after_insert
AFTER INSERT ON supply_items
FOR EACH ROW EXECUTE FUNCTION trg_supply_item_ins();

CREATE OR REPLACE FUNCTION trg_sale_item_ins() RETURNS trigger AS $$
DECLARE current_stock integer;
BEGIN
    SELECT stock INTO current_stock FROM parts WHERE id = NEW.part_id FOR UPDATE;
    IF current_stock < NEW.quantity THEN
        RAISE EXCEPTION 'Недостаточно запчасти на складе';
    END IF;
    UPDATE parts SET stock = stock - NEW.quantity WHERE id = NEW.part_id;
    RETURN NEW;
END; $$ LANGUAGE plpgsql;

CREATE TRIGGER sale_item_before_insert
BEFORE INSERT ON sale_items
FOR EACH ROW EXECUTE FUNCTION trg_sale_item_ins();

-- ХРАНИМАЯ ПРОЦЕДУРА (для добавления позиции поступления)
CREATE OR REPLACE PROCEDURE add_supply_item(
    p_supply_id integer, p_part_id integer, p_qty integer, p_price numeric
)
LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO supply_items(supply_id, part_id, quantity, purchase_price)
    VALUES (p_supply_id, p_part_id, p_qty, p_price);
END;
$$;

-- ДАННЫЕ
INSERT INTO suppliers (name, phone, city) VALUES
    ('ООО АвтоДеталь', '+79001110001', 'Москва'),
    ('ИП Иванов', '+79001110002', 'Казань');
INSERT INTO categories (name) VALUES ('Фильтры'), ('Тормоза'), ('Масла'), ('Электрика');
INSERT INTO parts (article, name, category_id, price, stock) VALUES
    ('F-001', 'Фильтр масляный', (SELECT id FROM categories WHERE name='Фильтры'), 450.00, 0),
    ('B-001', 'Колодки тормозные', (SELECT id FROM categories WHERE name='Тормоза'), 2500.00, 0),
    ('M-001', 'Масло 5W-40 4л', (SELECT id FROM categories WHERE name='Масла'), 1800.00, 0),
    ('E-001', 'Свеча зажигания', (SELECT id FROM categories WHERE name='Электрика'), 350.00, 0);
INSERT INTO customers (full_name, phone) VALUES
    ('Петров Пётр', '+79002220001'),
    ('Сидорова Анна', '+79002220002');
INSERT INTO employees (full_name, position) VALUES
    ('Смирнов Иван', 'продавец'),
    ('Кузнецова Мария', 'кладовщик');
INSERT INTO supplies (supplier_id, employee_id, supplied_on) VALUES
    ((SELECT id FROM suppliers WHERE name='ООО АвтоДеталь'),
     (SELECT id FROM employees WHERE full_name='Кузнецова Мария'), DATE '2026-01-10');
INSERT INTO supply_items (supply_id, part_id, quantity, purchase_price) VALUES
    (1, (SELECT id FROM parts WHERE article='F-001'), 20, 300.00),
    (1, (SELECT id FROM parts WHERE article='B-001'), 10, 1800.00),
    (1, (SELECT id FROM parts WHERE article='M-001'), 15, 1300.00),
    (1, (SELECT id FROM parts WHERE article='E-001'), 30, 200.00);
INSERT INTO sales (customer_id, employee_id, sold_on) VALUES
    ((SELECT id FROM customers WHERE full_name='Петров Пётр'),
     (SELECT id FROM employees WHERE full_name='Смирнов Иван'), DATE '2026-01-15');
INSERT INTO sale_items (sale_id, part_id, quantity, sale_price) VALUES
    (1, (SELECT id FROM parts WHERE article='F-001'), 2, 450.00),
    (1, (SELECT id FROM parts WHERE article='M-001'), 1, 1800.00);