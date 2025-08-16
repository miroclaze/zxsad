import json
import sqlite3
import os

# --- НАСТРОЙКИ ---
JSON_FILE = "orders.json"  # Имя вашего старого файла с данными
DB_FILE = "orders.db"      # Имя новой базы данных (будет создана)
# -----------------

def migrate_data():
    """
    Скрипт для разовой миграции данных из orders.json в базу данных SQLite (orders.db).
    """
    # 1. Проверяем, существует ли старый JSON-файл
    if not os.path.exists(JSON_FILE):
        print(f"Ошибка: Файл '{JSON_FILE}' не найден. Нечего мигрировать.")
        return

    print(f"Чтение данных из '{JSON_FILE}'...")
    try:
        with open(JSON_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        orders_to_migrate = data.get("orders", {})
    except (json.JSONDecodeError, FileNotFoundError) as e:
        print(f"Не удалось прочитать JSON файл: {e}")
        return

    if not orders_to_migrate:
        print("В файле JSON нет заказов для миграции. Завершение.")
        return

    # 2. Подключаемся к базе данных SQLite и создаем таблицу
    print(f"Подключение к базе данных '{DB_FILE}'...")
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Важно: Схема таблицы должна точно совпадать со схемой в основном боте
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,  -- Не AUTOINCREMENT, т.к. мы вставляем ID вручную
            user_id INTEGER NOT NULL,
            user_name TEXT NOT NULL,
            request TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("Таблица 'orders' в базе данных проверена/создана.")

    # 3. Переносим каждый заказ из JSON в SQLite
    print("\nНачинаем миграцию заказов...")
    migrated_count = 0
    skipped_count = 0

    for order_id_str, order_data in orders_to_migrate.items():
        try:
            order_id = int(order_id_str)
            # Используем "INSERT OR IGNORE", чтобы не было ошибки, если заказ с таким ID уже есть
            cursor.execute("""
                INSERT OR IGNORE INTO orders (id, user_id, user_name, request, status)
                VALUES (?, ?, ?, ?, ?)
            """, (
                order_id,
                order_data.get('user_id'),
                order_data.get('user_name'),
                order_data.get('request'),
                order_data.get('status', 'new') # Если статус не указан, ставим 'new'
            ))

            # cursor.rowcount вернет 1, если строка была вставлена, и 0, если была проигнорирована
            if cursor.rowcount > 0:
                print(f"  [OK] Заказ #{order_id} успешно перенесен.")
                migrated_count += 1
            else:
                print(f"  [!] Заказ #{order_id} уже существует в базе. Пропускаем.")
                skipped_count += 1

        except (ValueError, KeyError) as e:
            print(f"  [ОШИБКА] Не удалось обработать заказ с ID '{order_id_str}': {e}. Пропускаем.")

    # 4. Сохраняем изменения и закрываем соединение
    conn.commit()
    conn.close()

    print("\n--- Миграция завершена! ---")
    print(f"Успешно перенесено: {migrated_count} заказов.")
    print(f"Пропущено (уже существовали): {skipped_count} заказов.")
    print(f"\nТеперь вы можете безопасно использовать основной скрипт бота с новой базой данных '{DB_FILE}'.")
    print(f"Старый файл '{JSON_FILE}' можно заархивировать или удалить.")

if __name__ == "__main__":
    migrate_data()