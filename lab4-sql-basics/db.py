import sqlite3
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


# Вывод SQL-запроса, параметров и результата в консоль
def query(conn, title, sql, params=()):
    print(f"\n--- {title} ---")
    print(sql)
    if params:
        print("Параметры:", params)
    cursor = conn.execute(sql, params)
    if cursor.description:
        print(" | ".join(column[0] for column in cursor.description))
        rows = cursor.fetchall()
        for row in rows:
            print(row)
        if not rows:
            print("Нет записей")
    elif cursor.rowcount >= 0:
        print("Строк изменено:", cursor.rowcount)
    else:
        print("Выполнено")


# Вставка нескольких записей параметризованным запросом
def insert_many(conn, title, sql, values):
    print(f"\n--- {title} ---")
    print(sql)
    cursor = conn.executemany(sql, values)
    conn.commit()
    print("Строк добавлено:", cursor.rowcount)


def practical_example(conn):
    print("ПРАКТИЧЕСКИЙ ПРИМЕР: ГОРОДА")
    # Пересоздание таблицы обеспечивает одинаковый результат при повторном запуске.
    conn.execute("DROP TABLE IF EXISTS cities")
    query(conn, "01. CREATE TABLE", """
CREATE TABLE cities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    population INTEGER,
    country TEXT DEFAULT 'Россия',
    area REAL
)""".strip())

    cities = [
        ("Москва", 13000000, "Россия", 2561),
        ("Санкт-Петербург", 5600000, "Россия", 1439),
        ("Новосибирск", 1600000, "Россия", 505),
        ("Екатеринбург", 1500000, "Россия", 1112),
        ("Казань", 1250000, "Россия", 425),
        ("Алматы", 2000000, "Казахстан", 682),
    ]
    insert_many(conn, "02. INSERT",
                "INSERT INTO cities (name, population, country, area) VALUES (?, ?, ?, ?)", cities)
    query(conn, "03. SELECT", "SELECT * FROM cities")
    query(conn, "04. WHERE", "SELECT * FROM cities WHERE population > ?", (1500000,))
    query(conn, "05. ORDER BY", "SELECT * FROM cities ORDER BY population DESC")
    query(conn, "06. LIMIT", "SELECT * FROM cities ORDER BY id LIMIT 3")

    query(conn, "07. UPDATE", "UPDATE cities SET population = ? WHERE id = ?", (13500000, 1))
    query(conn, "Проверка UPDATE", "SELECT * FROM cities WHERE id = ?", (1,))
    query(conn, "08. DELETE", "DELETE FROM cities WHERE id = ?", (6,))
    query(conn, "Проверка DELETE", "SELECT COUNT(*) AS remaining FROM cities WHERE id = ?", (6,))

    query(conn, "09. Агрегатные функции",
          """SELECT COUNT(*) AS total, SUM(population) AS totalPopulation,
       AVG(population) AS avgPopulation, MAX(population) AS maxPopulation,
       MIN(population) AS minPopulation
FROM cities""")
    query(conn, "10. LIKE", "SELECT * FROM cities WHERE name LIKE ?", ("%бург%",))
    conn.commit()


def individual_task(conn):
    print("ВАРИАНТ № 2: ПОЛЬЗОВАТЕЛИ И КОМПАНИИ")
    # Миграция: создание таблиц и внешнего ключа из отдельного SQL-файла.
    print("\n--- 01. CREATE TABLE / FOREIGN KEY / init_db.sql ---")
    conn.executescript((BASE_DIR / "init_db.sql").read_text(encoding="utf-8"))
    for name in ("companies", "users"):
        print(conn.execute("SELECT sql FROM sqlite_master WHERE name = ?", (name,)).fetchone()[0])
    print("FOREIGN KEY:", conn.execute("PRAGMA foreign_key_list(users)").fetchall())

    companies = [(1, "TechSoft", "Москва"), (2, "DataLab", "Ставрополь")]
    users = [
        ("Иван", "ivan@example.com", 22, "Москва", 1),
        ("Анна", "anna@example.com", 24, "Ставрополь", 2),
        ("Алексей", "alex@example.com", 21, "Ставрополь", 2),
        ("Мария", "maria@example.com", 27, "Москва", 1),
        ("Ольга", "olga@example.com", 25, "Казань", None),
        ("Дмитрий", "dmitry@example.com", 30, "Казань", None),
    ]
    print("\n--- 02. INSERT ---")
    sql = "INSERT INTO companies (id, name, city) VALUES (?, ?, ?)"
    print(sql)
    print("Компаний добавлено:", conn.executemany(sql, companies).rowcount)
    sql = "INSERT INTO users (name, email, age, city, company_id) VALUES (?, ?, ?, ?, ?)"
    print(sql)
    print("Пользователей добавлено:", conn.executemany(sql, users).rowcount)
    conn.commit()
    query(conn, "03. SELECT", "SELECT * FROM users")
    query(conn, "04. WHERE", "SELECT * FROM users WHERE city = ?", ("Ставрополь",))
    query(conn, "05. UPDATE", "UPDATE users SET age = ? WHERE id = ?", (23, 1))
    query(conn, "Проверка UPDATE", "SELECT id, name, age FROM users WHERE id = ?", (1,))
    query(conn, "06. DELETE", "DELETE FROM users WHERE id = ?", (6,))
    query(conn, "Проверка DELETE", "SELECT COUNT(*) AS remaining FROM users WHERE id = ?", (6,))
    conn.commit()

    query(conn, "07. ORDER BY ASC", "SELECT id, name, age FROM users ORDER BY name ASC")
    query(conn, "08. ORDER BY DESC", "SELECT id, name, age FROM users ORDER BY age DESC")
    query(conn, "09. LIMIT / OFFSET: страница 1",
          "SELECT id, name, age FROM users ORDER BY id LIMIT 2 OFFSET 0")
    query(conn, "10. LIMIT / OFFSET: страница 2",
          "SELECT id, name, age FROM users ORDER BY id LIMIT 2 OFFSET 2")
    query(conn, "11. LIKE", "SELECT id, name FROM users WHERE name LIKE ?", ("%Ан%",))
    query(conn, "12. BETWEEN", "SELECT id, name, age FROM users WHERE age BETWEEN ? AND ?", (22, 25))
    query(conn, "13. IN", "SELECT id, name, city FROM users WHERE city IN (?, ?)", ("Москва", "Ставрополь"))
    query(conn, "14. Агрегатные функции",
          """SELECT COUNT(*) AS total, AVG(age) AS avg_age, MAX(age) AS max_age,
       MIN(age) AS min_age, SUM(age) AS sum_age
FROM users""")
    query(conn, "15. GROUP BY",
          "SELECT city, COUNT(*) AS total FROM users GROUP BY city ORDER BY city")
    query(conn, "16. INNER JOIN",
          """SELECT users.name, companies.name AS company
FROM users INNER JOIN companies ON users.company_id = companies.id
ORDER BY users.id""")
    query(conn, "17. LEFT JOIN",
          """SELECT users.name, companies.name AS company
FROM users LEFT JOIN companies ON users.company_id = companies.id
ORDER BY users.id""")
    query(conn, "18. GROUP BY / HAVING",
          """SELECT city, COUNT(*) AS total FROM users GROUP BY city
HAVING COUNT(*) >= 2 ORDER BY city""")
    query(conn, "19. Подзапрос",
          "SELECT name, age FROM users WHERE age > (SELECT AVG(age) FROM users)")

    # Две транзакции: сохранение и отмена изменения.
    print("\n--- 20. Транзакция BEGIN / COMMIT ---")
    conn.execute("BEGIN")
    print("BEGIN")
    conn.execute("UPDATE users SET age = ? WHERE id = ?", (26, 5))
    print("UPDATE users SET age = 26 WHERE id = 5")
    conn.commit()
    print("COMMIT")
    query(conn, "Проверка COMMIT", "SELECT id, name, age FROM users WHERE id = 5")

    print("\n--- 21. Транзакция BEGIN / ROLLBACK ---")
    conn.execute("BEGIN")
    print("BEGIN")
    conn.execute("UPDATE users SET age = ? WHERE id = ?", (40, 5))
    print("UPDATE users SET age = 40 WHERE id = 5")
    query(conn, "До ROLLBACK", "SELECT id, name, age FROM users WHERE id = 5")
    conn.rollback()
    print("ROLLBACK")
    query(conn, "После ROLLBACK", "SELECT id, name, age FROM users WHERE id = 5")

    query(conn, "22. CREATE INDEX", "CREATE INDEX idx_users_city ON users(city)")
    query(conn, "Проверка индекса",
          "SELECT name, sql FROM sqlite_master WHERE type = 'index' AND name = 'idx_users_city'")
    conn.commit()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("example", "variant"):
        print("Запуск: python db.py example или python db.py variant")
        sys.exit(1)
    conn = sqlite3.connect(BASE_DIR / "lab4.db")
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        print("SQLite:", sqlite3.sqlite_version)
        if sys.argv[1] == "example":
            practical_example(conn)
        else:
            individual_task(conn)
        print("\nРабота завершена.")
    finally:
        conn.close()
