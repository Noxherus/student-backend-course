from datetime import datetime
import re
from flask import Flask, jsonify, request, abort
from werkzeug.exceptions import HTTPException, NotFound

app = Flask(__name__)
app.json.ensure_ascii = False

# Данные практического примера из методических указаний
cities = [
    {"id": 1, "name": "Москва", "population": 13000000, "country": "Россия", "area": 2561},
    {"id": 2, "name": "Санкт-Петербург", "population": 5600000, "country": "Россия", "area": 1439},
    {"id": 3, "name": "Новосибирск", "population": 1600000, "country": "Россия", "area": 505},
    {"id": 4, "name": "Екатеринбург", "population": 1500000, "country": "Россия", "area": 1112},
    {"id": 5, "name": "Казань", "population": 1250000, "country": "Россия", "area": 425},
]

# Вариант № 2: пользователи и компании
users = [
    {"id": 1, "name": "Иван", "email": "ivan@example.com", "age": 22, "city": "Москва"},
    {"id": 2, "name": "Анна", "email": "anna@example.com", "age": 24, "city": "Ставрополь"},
    {"id": 3, "name": "Алексей", "email": "alex@example.com", "age": 21, "city": "Ставрополь"},
]
companies = [
    {"id": 1, "name": "TechSoft", "city": "Москва"},
    {"id": 2, "name": "DataLab", "city": "Ставрополь"},
]
posts = [
    {"id": 1, "user_id": 1, "title": "Первый пост"},
    {"id": 2, "user_id": 2, "title": "Знакомство с Flask"},
    {"id": 3, "user_id": 2, "title": "Работа с API"},
]
comments = [
    {"id": 1, "post_id": 1, "text": "Интересная публикация"},
    {"id": 2, "post_id": 2, "text": "Спасибо за пост"},
]


# Консольное логирование запросов
@app.before_request
def log_request():
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
          f"{request.method} {request.full_path.rstrip('?')} IP={request.remote_addr}",
          flush=True)


# Проверка параметров пути и query-параметров
def positive_int(value, field, maximum=None):
    if not re.fullmatch(r"[0-9]+", str(value)):
        abort(400, description=f"{field} должен быть целым положительным числом")
    try:
        number = int(value)
    except ValueError:
        abort(400, description=f"Некорректное значение {field}")
    if number < 1:
        abort(400, description=f"{field} должен быть >= 1")
    if maximum is not None and number > maximum:
        abort(400, description=f"{field} должен быть от 1 до {maximum}")
    return number


def path_text(value, field):
    value = value.strip()
    if not value or len(value) > 100:
        abort(400, description=f"{field}: требуется строка длиной от 1 до 100 символов")
    return value


def find_item(items, item_id, message):
    result = next((item for item in items if item["id"] == item_id), None)
    if result is None:
        abort(404, description=message)
    return result


# Поиск, сортировка и пагинация
def query_list(items, key, sortable, filterable=()):
    result = list(items)
    search = request.args.get("search", "").strip()
    if len(search) > 100:
        abort(400, description="search не должен превышать 100 символов")
    if search:
        result = [item for item in result if search.casefold() in item["name"].casefold()]

    # Фильтрация для практического примера по стране
    if key == "cities" and "country" in request.args:
        country = path_text(request.args["country"], "country")
        result = [item for item in result if item["country"].casefold() == country.casefold()]

    # Фильтрация в индивидуальном задании: field:value
    if "filter" in request.args:
        field, sep, value = request.args["filter"].partition(":")
        if not sep or field not in filterable or not value.strip():
            abort(400, description="filter должен иметь формат city:значение или age:число")
        value = path_text(value, field)
        if field == "age":
            if not re.fullmatch(r"[0-9]{1,3}", value) or int(value) > 120:
                abort(400, description="age должен быть целым числом от 0 до 120")
            result = [item for item in result if item["age"] == int(value)]
        else:
            result = [item for item in result if item[field].casefold() == value.casefold()]

    sort = request.args.get("sort", "id")
    order = request.args.get("order", "asc")
    if sort not in sortable:
        abort(400, description=f"sort должен быть одним из: {', '.join(sortable)}")
    if order not in ("asc", "desc"):
        abort(400, description="order должен быть asc или desc")
    result.sort(key=lambda item: item[sort].casefold()
                if isinstance(item[sort], str) else item[sort],
                reverse=order == "desc")

    page = positive_int(request.args.get("page", "1"), "page")
    limit = positive_int(request.args.get("limit", "10"), "limit", 100)
    total = len(result)
    start = (page - 1) * limit
    return jsonify({"count": total, "page": page, "limit": limit,
                    "totalPages": (total + limit - 1) // limit,
                    key: result[start:start + limit]})


# Практический пример: города
@app.route("/cities")
def get_cities():
    return query_list(cities, "cities", ("id", "name", "population", "area"))


@app.route("/cities/<city_id>")
def get_city(city_id):
    return jsonify(find_item(cities, positive_int(city_id, "city_id"), "Город не найден"))


@app.route("/cities/<city_id>/area")
def get_city_area(city_id):
    city = find_item(cities, positive_int(city_id, "city_id"), "Город не найден")
    return jsonify({"city": city["name"], "area": city["area"], "unit": "км²"})


@app.route("/countries/<country>/cities")
def get_country_cities(country):
    country = path_text(country, "country")
    result = [city for city in cities if city["country"].casefold() == country.casefold()]
    return jsonify({"country": country, "count": len(result), "cities": result})


@app.route("/cities/<city_id>/details")
def get_city_details(city_id):
    city = find_item(cities, positive_int(city_id, "city_id"), "Город не найден")
    return jsonify({
        "city": city,
        "districts": [
            {"id": 1, "name": "Центральный", "cityId": city["id"]},
            {"id": 2, "name": "Северный", "cityId": city["id"]},
        ],
        "attractions": ["Кремль", "Парк", "Музей"]
    })


@app.route("/countries/<country>/cities/<city_id>")
def get_country_city(country, city_id):
    country = path_text(country, "country")
    city = find_item(cities, positive_int(city_id, "city_id"), "Город не найден")
    if city["country"].casefold() != country.casefold():
        abort(404, description="Город не найден в указанной стране")
    return jsonify({"country": country, "city": city})


# Индивидуальное задание: базовый и средний уровни
@app.route("/users")
def get_users():
    return query_list(users, "users", ("id", "name", "age"), ("city", "age"))


@app.route("/users/<user_id>")
def get_user(user_id):
    return jsonify(find_item(users, positive_int(user_id, "user_id"), "Пользователь не найден"))


@app.route("/users/<user_id>/posts")
def get_user_posts(user_id):
    user = find_item(users, positive_int(user_id, "user_id"), "Пользователь не найден")
    result = [post for post in posts if post["user_id"] == user["id"]]
    return jsonify({"user_id": user["id"], "count": len(result), "posts": result})


@app.route("/cities/<city>/users")
def get_city_users(city):
    city = path_text(city, "city")
    result = [user for user in users if user["city"].casefold() == city.casefold()]
    return jsonify({"city": city, "count": len(result), "users": result})


# Продвинутый уровень: связь компаний и пользователей по городу
@app.route("/companies/<company_id>/users")
def get_company_users(company_id):
    company = find_item(companies, positive_int(company_id, "company_id"), "Компания не найдена")
    result = [user for user in users if user["city"].casefold() == company["city"].casefold()]
    return jsonify({"company": company, "count": len(result), "users": result})


@app.route("/companies/<company_id>/users/<user_id>")
def get_company_user(company_id, user_id):
    company = find_item(companies, positive_int(company_id, "company_id"), "Компания не найдена")
    user = find_item(users, positive_int(user_id, "user_id"), "Пользователь не найден")
    if user["city"].casefold() != company["city"].casefold():
        abort(404, description="Пользователь не связан с указанной компанией")
    return jsonify({"company": company, "user": user})


# Маршрут с тремя параметрами пути
@app.route("/users/<user_id>/posts/<post_id>/comments/<comment_id>")
def get_user_post_comment(user_id, post_id, comment_id):
    user = find_item(users, positive_int(user_id, "user_id"), "Пользователь не найден")
    post = find_item(posts, positive_int(post_id, "post_id"), "Пост не найден")
    comment = find_item(comments, positive_int(comment_id, "comment_id"), "Комментарий не найден")
    if post["user_id"] != user["id"] or comment["post_id"] != post["id"]:
        abort(404, description="Связанный ресурс не найден")
    return jsonify({"user_id": user["id"], "post": post, "comment": comment})


# Статистика возраста
@app.route("/users/stats")
def get_users_stats():
    ages = [user["age"] for user in users]
    return jsonify({
        "count": len(ages),
        "average_age": round(sum(ages) / len(ages), 2) if ages else None,
        "min_age": min(ages) if ages else None,
        "max_age": max(ages) if ages else None,
    })


# Проверка глобального обработчика 500 только в режиме разработки
@app.route("/test-error")
def test_error():
    if not app.debug:
        abort(404, description="Маршрут не найден")
    raise RuntimeError("Тестовая ошибка сервера")


# Wildcard-маршрут
@app.route("/<path:unknown>")
def not_found(unknown):
    abort(404, description="Маршрут не найден")


# Глобальная обработка ошибок
@app.errorhandler(Exception)
def handle_error(error):
    if isinstance(error, HTTPException):
        message = error.description
        if error.code == 404 and message == NotFound.description:
            message = "Маршрут не найден"
        return jsonify({"error": message}), error.code
    app.logger.exception("Внутренняя ошибка сервера")
    return jsonify({"error": "Внутренняя ошибка сервера"}), 500


if __name__ == "__main__":
    app.run(port=3000, debug=True)
