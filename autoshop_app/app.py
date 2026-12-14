import os
import subprocess
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = "secret"

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_PORT = os.environ.get("DB_PORT", "5432")
DB_NAME = os.environ.get("DB_NAME", "autoshop")
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "pupu")

PSQL = r"C:\Program Files\PostgreSQL\19\bin\psql.exe"

TABLES = {
    "suppliers": {
        "title": "Поставщики",
        "pk": ["id"],
        "fields": [
            {"name": "name", "label": "Название", "type": "text"},
            {"name": "phone", "label": "Телефон", "type": "text"},
            {"name": "city", "label": "Город", "type": "text"},
        ],
    },
    "categories": {
        "title": "Категории",
        "pk": ["id"],
        "fields": [
            {"name": "name", "label": "Название", "type": "text"},
        ],
    },
    "parts": {
        "title": "Запчасти",
        "pk": ["id"],
        "fields": [
            {"name": "article", "label": "Артикул", "type": "text"},
            {"name": "name", "label": "Название", "type": "text"},
            {"name": "category_id", "label": "Категория", "type": "fk",
             "ref": "categories", "display": "name"},
            {"name": "price", "label": "Цена", "type": "number"},
            {"name": "stock", "label": "Остаток", "type": "number"},
        ],
    },
    "customers": {
        "title": "Клиенты",
        "pk": ["id"],
        "fields": [
            {"name": "full_name", "label": "ФИО", "type": "text"},
            {"name": "phone", "label": "Телефон", "type": "text"},
        ],
    },
    "employees": {
        "title": "Сотрудники",
        "pk": ["id"],
        "fields": [
            {"name": "full_name", "label": "ФИО", "type": "text"},
            {"name": "position", "label": "Должность", "type": "select",
             "options": ["продавец", "кладовщик", "менеджер"]},
        ],
    },
    "supplies": {
        "title": "Поступления",
        "pk": ["id"],
        "fields": [
            {"name": "supplier_id", "label": "Поставщик", "type": "fk",
             "ref": "suppliers", "display": "name"},
            {"name": "employee_id", "label": "Сотрудник", "type": "fk",
             "ref": "employees", "display": "full_name"},
            {"name": "supplied_on", "label": "Дата", "type": "date"},
        ],
    },
    "supply_items": {
        "title": "Позиции поступлений",
        "pk": ["supply_id", "part_id"],
        "fields": [
            {"name": "supply_id", "label": "Поступление", "type": "fk",
             "ref": "supplies", "display": "id"},
            {"name": "part_id", "label": "Запчасть", "type": "fk",
             "ref": "parts", "display": "name"},
            {"name": "quantity", "label": "Количество", "type": "number"},
            {"name": "purchase_price", "label": "Закупочная цена", "type": "number"},
        ],
    },
    "sales": {
        "title": "Продажи",
        "pk": ["id"],
        "fields": [
            {"name": "customer_id", "label": "Клиент", "type": "fk",
             "ref": "customers", "display": "full_name"},
            {"name": "employee_id", "label": "Сотрудник", "type": "fk",
             "ref": "employees", "display": "full_name"},
            {"name": "sold_on", "label": "Дата", "type": "date"},
        ],
    },
    "sale_items": {
        "title": "Позиции продаж",
        "pk": ["sale_id", "part_id"],
        "fields": [
            {"name": "sale_id", "label": "Продажа", "type": "fk",
             "ref": "sales", "display": "id"},
            {"name": "part_id", "label": "Запчасть", "type": "fk",
             "ref": "parts", "display": "name"},
            {"name": "quantity", "label": "Количество", "type": "number"},
            {"name": "sale_price", "label": "Цена продажи", "type": "number"},
        ],
    },
}


def psql(query):
    env = os.environ.copy()
    env["PGPASSWORD"] = DB_PASSWORD
    env["PGCLIENTENCODING"] = "UTF8"
    cmd = [
        PSQL, "-h", DB_HOST, "-p", DB_PORT, "-U", DB_USER,
        "-d", DB_NAME, "-A", "-t", "-F", "|", "-v", "ON_ERROR_STOP=1", "-c", query
    ]
    p = subprocess.run(cmd, capture_output=True, env=env)
    out = p.stdout.decode("utf-8", errors="replace").strip()
    err = p.stderr.decode("utf-8", errors="replace").strip()
    if p.returncode != 0 or "ERROR" in out or "ОШИБКА" in out:
        err = err or out or "Ошибка БД"
    return out, err


@app.context_processor
def inject_tables():
    return {"config_tables": TABLES}


def get_lookups(cfg):
    lookups = {}
    for f in cfg["fields"]:
        if f["type"] == "fk":
            out, _ = psql(f"SELECT id, {f['display']} FROM {f['ref']} ORDER BY 2;")
            rows = []
            for line in out.splitlines():
                if "|" in line:
                    i, label = line.split("|", 1)
                    rows.append({"id": i, "label": label})
            lookups[f["name"]] = rows
    return lookups


@app.route("/")
def index():
    return render_template("index.html", tables=TABLES)


@app.route("/table/<table_name>")
def list_table(table_name):
    if table_name not in TABLES:
        return "Таблица не найдена", 404
    cfg = TABLES[table_name]
    cols = ["id"] + [f["name"] for f in cfg["fields"]]
    out, err = psql(f"SELECT {', '.join(cols)} FROM {table_name} ORDER BY 1;")
    rows = []
    for line in out.splitlines():
        vals = line.split("|")
        if len(vals) == len(cols):
            rows.append(dict(zip(cols, vals)))
    lookups = {}
    for f in cfg["fields"]:
        if f["type"] == "fk":
            out2, _ = psql(f"SELECT id, {f['display']} FROM {f['ref']};")
            m = {}
            for line in out2.splitlines():
                if "|" in line:
                    i, label = line.split("|", 1)
                    m[i] = label
            lookups[f["name"]] = m
    return render_template("list.html", table_name=table_name, cfg=cfg,
                           rows=rows, lookups=lookups)


@app.route("/table/<table_name>/add", methods=["GET", "POST"])
def add_row(table_name):
    if table_name not in TABLES:
        return "Таблица не найдена", 404
    cfg = TABLES[table_name]
    if request.method == "POST":
        cols = [f["name"] for f in cfg["fields"]]
        vals = [request.form.get(c, "").replace("'", "''") for c in cols]
        vals_sql = ", ".join(
            f"'{v}'" if v != "" else "NULL" for v in vals
        )
        query = f"INSERT INTO {table_name} ({', '.join(cols)}) VALUES ({vals_sql});"
        _, err = psql(query)
        if err:
            flash("Ошибка БД: проверьте правильность данных", "error")
        else:
            return redirect(url_for("list_table", table_name=table_name))
    return render_template("form.html", table_name=table_name, cfg=cfg,
                           lookups=get_lookups(cfg), row=request.form,
                           action="add")


@app.route("/table/<table_name>/edit", methods=["GET", "POST"])
def edit_row(table_name):
    if table_name not in TABLES:
        return "Таблица не найдена", 404
    cfg = TABLES[table_name]
    pk_fields = cfg["pk"]
    pk_vals = [request.args.get(p) for p in pk_fields]
    if request.method == "POST":
        pk_vals = [request.form.get(p) for p in pk_fields]
        cols = [f["name"] for f in cfg["fields"]]
        vals = [request.form.get(c, "").replace("'", "''") for c in cols]
        set_clause = ", ".join(
            f"{c} = '{v}'" if v != "" else f"{c} = NULL"
            for c, v in zip(cols, vals)
        )
        where = " AND ".join(
            f"{p} = '{v}'" for p, v in zip(pk_fields, pk_vals)
        )
        query = f"UPDATE {table_name} SET {set_clause} WHERE {where};"
        _, err = psql(query)
        if err:
            flash("Ошибка БД: проверьте правильность данных", "error")
        else:
            return redirect(url_for("list_table", table_name=table_name))
        return render_template("form.html", table_name=table_name, cfg=cfg,
                               lookups=get_lookups(cfg), row=request.form,
                               action="edit", pk_vals=pk_vals)
    cols = ["id"] + [f["name"] for f in cfg["fields"]]
    where = " AND ".join(
        f"{p} = '{v}'" for p, v in zip(pk_fields, pk_vals)
    )
    out, _ = psql(f"SELECT {', '.join(cols)} FROM {table_name} WHERE {where};")
    row = {}
    if out:
        vals = out.split("|")
        if len(vals) == len(cols):
            row = dict(zip(cols, vals))
    if not row:
        return "Строка не найдена", 404
    return render_template("form.html", table_name=table_name, cfg=cfg,
                           lookups=get_lookups(cfg), row=row,
                           action="edit", pk_vals=pk_vals)


@app.route("/table/<table_name>/delete", methods=["POST"])
def delete_row(table_name):
    if table_name not in TABLES:
        return "Таблица не найдена", 404
    cfg = TABLES[table_name]
    pk_vals = [request.form.get(p) for p in cfg["pk"]]
    where = " AND ".join(
        f"{p} = '{v}'" for p, v in zip(cfg["pk"], pk_vals)
    )
    _, err = psql(f"DELETE FROM {table_name} WHERE {where};")
    if err:
        flash("Ошибка БД: проверьте правильность данных", "error")
    return redirect(url_for("list_table", table_name=table_name))


if __name__ == "__main__":
    app.run(debug=True)