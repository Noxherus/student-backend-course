
import re
import logging
from pathlib import Path
from werkzeug.exceptions import HTTPException

from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False


# Настройка отдельного журнала HTTP-запросов
access_logger = logging.getLogger('access')
access_logger.setLevel(logging.INFO)
access_logger.propagate = False

file_handler = logging.FileHandler(
    Path(__file__).with_name('access.log'),
    encoding='utf-8'
)

file_handler.setFormatter(
    logging.Formatter('%(asctime)s - %(message)s')
)

access_logger.addHandler(file_handler)


# Запись всех HTTP-запросов в журнал
@app.after_request
def log_request(response):
    access_logger.info(
        f"{request.method} {request.path} "
        f"- {response.status_code}"
    )

    return response


# Хранение данных пользователей в памяти сервера
users = [
    {
        "id": 1,
        "name": "Иван",
        "email": "ivan@example.com",
        "age": 22,
        "city": "Москва"
    },
    {
        "id": 2,
        "name": "Анна",
        "email": "anna@example.com",
        "age": 24,
        "city": "Ставрополь"
    },
    {
        "id": 3,
        "name": "Алексей",
        "email": "alex@example.com",
        "age": 21,
        "city": "Ставрополь"
    }
]


# Получение списка, поиск, сортировка и пагинация
@app.route('/users', methods=['GET'])
def get_users():
    search = request.args.get('search', '').strip().casefold()
    sort = request.args.get('sort', 'id')
    order = request.args.get('order', 'asc')

    result = users.copy()

    # Поиск по имени
    if search:
        result = [
            user for user in result
            if search in user["name"].casefold()
        ]

    # Проверка параметров сортировки
    allowed_fields = ['id', 'name', 'email', 'age', 'city']

    if sort not in allowed_fields:
        return jsonify({
            "error": "Недопустимое поле сортировки"
        }), 400

    if order not in ['asc', 'desc']:
        return jsonify({
            "error": "Порядок сортировки должен быть asc или desc"
        }), 400

    # Сортировка пользователей
    result.sort(
        key=lambda user: user[sort],
        reverse=(order == 'desc')
    )

    # Проверка параметров пагинации
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
    except ValueError:
        return jsonify({
            "error": "Параметры page и limit должны быть целыми числами"
        }), 400

    if page < 1 or limit < 1 or limit > 100:
        return jsonify({
            "error": "Некорректные параметры пагинации"
        }), 400

    # Разделение результатов на страницы
    total = len(result)
    start = (page - 1) * limit
    end = start + limit
    paginated_users = result[start:end]

    return jsonify({
        "count": len(paginated_users),
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": (total + limit - 1) // limit,
        "users": paginated_users
    }), 200


# Получение пользователя по идентификатору
@app.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    for user in users:
        if user["id"] == user_id:
            return jsonify(user), 200

    return jsonify({
        "error": "Пользователь не найден"
    }), 404


# Создание нового пользователя
@app.route('/users', methods=['POST'])
def create_user():
    data = request.get_json(silent=True)

    error = validate_user(data)

    if error:
        return jsonify({"error": error}), 400

    new_id = max((user["id"] for user in users), default=0) + 1

    new_user = {
        "id": new_id,
        "name": data["name"],
        "email": data["email"],
        "age": data["age"],
        "city": data["city"]
    }

    users.append(new_user)

    return jsonify(new_user), 201


# Валидация данных пользователя
def validate_user(data):
    required_fields = ['name', 'email', 'age', 'city']

    if not isinstance(data, dict):
        return "Некорректный формат JSON"

    for field in required_fields:
        if field not in data:
            return f"Поле {field} обязательно"

    if not isinstance(data["name"], str) or not data["name"].strip():
        return "Имя не должно быть пустым"

    if not isinstance(data["email"], str) or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", data["email"]
    ):
        return "Некорректный адрес электронной почты"

    if type(data["age"]) is not int or not 0 <= data["age"] <= 120:
        return "Возраст должен быть целым числом от 0 до 120"

    if not isinstance(data["city"], str) or not data["city"].strip():
        return "Название города не должно быть пустым"

    return None


# Полное обновление данных пользователя
@app.route('/users/<int:user_id>', methods=['PUT'])
def update_user(user_id):
    user = next((u for u in users if u["id"] == user_id), None)

    if user is None:
        return jsonify({"error": "Пользователь не найден"}), 404

    data = request.get_json(silent=True)

    error = validate_user(data)

    if error:
        return jsonify({"error": error}), 400

    user["name"] = data["name"]
    user["email"] = data["email"]
    user["age"] = data["age"]
    user["city"] = data["city"]

    return jsonify(user), 200


# Удаление пользователя по идентификатору
@app.route('/users/<int:user_id>', methods=['DELETE'])
def delete_user(user_id):
    user = next((u for u in users if u["id"] == user_id), None)

    if user is None:
        return jsonify({"error": "Пользователь не найден"}), 404

    users.remove(user)

    return '', 204


# Частичное обновление данных пользователя
@app.route('/users/<int:user_id>', methods=['PATCH'])
def patch_user(user_id):
    user = next((u for u in users if u["id"] == user_id), None)

    if user is None:
        return jsonify({"error": "Пользователь не найден"}), 404

    data = request.get_json(silent=True)

    # Проверка формата входных данных
    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "Не указаны данные для обновления"
        }), 400

    # Проверка допустимых полей
    allowed_fields = ['name', 'email', 'age', 'city']

    if any(field not in allowed_fields for field in data):
        return jsonify({
            "error": "Недопустимое поле для обновления"
        }), 400

    # Объединение старых и новых данных
    updated_user = user.copy()
    updated_user.update(data)

    # Валидация обновлённых данных
    error = validate_user(updated_user)

    if error:
        return jsonify({"error": error}), 400

    # Сохранение изменений
    user.update(data)

    return jsonify(user), 200


# Массовое создание пользователей
@app.route('/users/bulk', methods=['POST'])
def create_users_bulk():
    data = request.get_json(silent=True)

    # Проверка входного массива
    if not isinstance(data, list) or not data:
        return jsonify({
            "error": "Необходимо передать непустой массив пользователей"
        }), 400

    # Валидация всех пользователей
    for index, item in enumerate(data):
        error = validate_user(item)

        if error:
            return jsonify({
                "error": f"Объект {index + 1}: {error}"
            }), 400

    # Генерация идентификаторов
    next_id = max((u["id"] for u in users), default=0) + 1
    created_users = []

    # Создание новых пользователей
    for item in data:
        new_user = {
            "id": next_id,
            "name": item["name"],
            "email": item["email"],
            "age": item["age"],
            "city": item["city"]
        }

        created_users.append(new_user)
        next_id += 1

    users.extend(created_users)

    return jsonify({
        "count": len(created_users),
        "users": created_users
    }), 201


# Массовое удаление всех пользователей
@app.route('/users', methods=['DELETE'])
def delete_all_users():
    users.clear()

    return '', 204


# Получение статистики пользователей
@app.route('/users/stats', methods=['GET'])
def get_users_stats():
    count = len(users)

    # Вычисление среднего возраста
    average_age = (
        round(sum(user["age"] for user in users) / count, 2)
        if count > 0 else None
    )

    return jsonify({
        "count": count,
        "average_age": average_age
    }), 200


# Получение пользователей из того же города
@app.route('/users/<int:user_id>/related', methods=['GET'])
def get_related_users(user_id):
    user = next((u for u in users if u["id"] == user_id), None)

    if user is None:
        return jsonify({
            "error": "Пользователь не найден"
        }), 404

    # Поиск других пользователей из того же города
    related_users = [
        u for u in users
        if u["city"].casefold() == user["city"].casefold()
        and u["id"] != user_id
    ]

    return jsonify({
        "user_id": user_id,
        "city": user["city"],
        "count": len(related_users),
        "users": related_users
    }), 200


# Глобальный обработчик ошибок
@app.errorhandler(Exception)
def handle_error(error):

    # Обработка стандартных HTTP-ошибок
    if isinstance(error, HTTPException):
        return jsonify({
            "error": error.description
        }), error.code

    # Обработка непредвиденных ошибок сервера
    app.logger.exception("Внутренняя ошибка сервера")

    return jsonify({
        "error": "Внутренняя ошибка сервера"
    }), 500


# Запуск сервера в режиме разработки
if __name__ == '__main__':
    app.run(port=3000, debug=True)
