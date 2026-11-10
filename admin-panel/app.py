"""AI Admin — простая админка для управления агентами и базой знаний.

Запуск:
    python app.py
Открыть: http://127.0.0.1:5000
"""
import os
import sqlite3
from datetime import datetime

from flask import Flask, jsonify, request, send_from_directory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(BASE_DIR, "admin.db")

app = Flask(__name__)


def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def add_log(conn, action: str, message: str, level: str = "info", agent_id=None) -> None:
    conn.execute(
        "INSERT INTO logs (agent_id, action, message, level, created_at) VALUES (?, ?, ?, ?, ?)",
        (agent_id, action, message, level, now()),
    )


def parse_active(value) -> int:
    return 1 if str(value) in ("1", "true", "True", "on") else 0


def init_db() -> None:
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS agents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT DEFAULT '',
            description TEXT DEFAULT '',
            model TEXT DEFAULT 'gpt-4o-mini',
            system_prompt TEXT DEFAULT '',
            status TEXT DEFAULT 'active',
            created_at TEXT,
            updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            section TEXT DEFAULT '',
            content TEXT DEFAULT '',
            status TEXT DEFAULT 'active',
            created_at TEXT,
            updated_at TEXT
        );
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT DEFAULT '',
            role TEXT DEFAULT 'viewer',
            active INTEGER DEFAULT 1,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        );
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER,
            action TEXT,
            message TEXT,
            level TEXT DEFAULT 'info',
            created_at TEXT
        );
        """
    )

    for key, value in [
        ("default_model", "gpt-4o-mini"),
        ("temperature", "0.3"),
        ("max_tokens", "2000"),
        ("api_key", ""),
    ]:
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (key, value)
        )

    if conn.execute("SELECT COUNT(*) FROM agents").fetchone()[0] == 0:
        for name, role, desc, model, prompt in [
            ("Оркестратор", "Координация задач",
             "Распределяет задачи между агентами и следит за статусами",
             "gpt-4o-mini",
             "Ты оркестратор. Распределяй задачи и следи за выполнением."),
            ("Аналитик данных", "Аналитика",
             "Анализирует выгрузки, ищет аномалии, строит отчёты",
             "gpt-4o-mini",
             "Ты аналитик. Работай с данными и объясняй выводы."),
            ("RAG-ассистент", "База знаний",
             "Отвечает по документам, цитирует источники",
             "gpt-4o-mini",
             "Ты ассистент базы знаний. Отвечай только по документам, с цитатой и ссылкой."),
        ]:
            conn.execute(
                "INSERT INTO agents (name, role, description, model, system_prompt, status, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, 'active', ?, ?)",
                (name, role, desc, model, prompt, now(), now()),
            )

    if conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0] == 0:
        for title, section, content in [
            ("Регламент работы с рекламными кампаниями", "Маркетинг",
             "Порядок запуска и ведения рекламных кампаний."),
            ("Инструкция по возвратам и обменам", "Продажи",
             "Порядок действий при возврате товара."),
            ("Типовые вопросы клиентов", "Поддержка",
             "Частые вопросы и ответы для поддержки."),
        ]:
            conn.execute(
                "INSERT INTO documents (title, section, content, status, created_at, updated_at) "
                "VALUES (?, ?, ?, 'active', ?, ?)",
                (title, section, content, now(), now()),
            )

    if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
        for name, email, role in [
            ("Александра", "admin@example.com", "admin"),
            ("Менеджер", "manager@example.com", "manager"),
        ]:
            conn.execute(
                "INSERT INTO users (name, email, role, active, created_at) VALUES (?, ?, ?, 1, ?)",
                (name, email, role, now()),
            )

    if conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0] == 0:
        add_log(conn, "system", "Админка запущена")
        add_log(conn, "create", "Тестовый агент создан", agent_id=1)

    conn.commit()
    conn.close()


def rows(conn, sql: str, params=()) -> list:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


@app.get("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.get("/api/stats")
def get_stats():
    conn = get_db()
    data = {
        "agents": conn.execute("SELECT COUNT(*) FROM agents").fetchone()[0],
        "documents": conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0],
        "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "logs": conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0],
    }
    conn.close()
    return jsonify(data)


# ---------- Агенты ----------

@app.get("/api/agents")
def list_agents():
    conn = get_db()
    data = rows(conn, "SELECT * FROM agents ORDER BY id DESC")
    conn.close()
    return jsonify(data)


@app.post("/api/agents")
def create_agent():
    body = request.get_json(force=True) or {}
    if not body.get("name"):
        return jsonify({"error": "Укажите название агента"}), 400
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO agents (name, role, description, model, system_prompt, status, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            body.get("name"), body.get("role", ""), body.get("description", ""),
            body.get("model", "gpt-4o-mini"), body.get("system_prompt", ""),
            body.get("status", "active"), now(), now(),
        ),
    )
    agent_id = cur.lastrowid
    add_log(conn, "create", f"Агент «{body.get('name')}» создан", agent_id=agent_id)
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "id": agent_id}), 201


@app.put("/api/agents/<int:agent_id>")
def update_agent(agent_id):
    body = request.get_json(force=True) or {}
    conn = get_db()
    agent = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    if not agent:
        conn.close()
        return jsonify({"error": "Агент не найден"}), 404
    conn.execute(
        "UPDATE agents SET name=?, role=?, description=?, model=?, system_prompt=?, status=?, updated_at=? WHERE id=?",
        (
            body.get("name", agent["name"]), body.get("role", agent["role"]),
            body.get("description", agent["description"]), body.get("model", agent["model"]),
            body.get("system_prompt", agent["system_prompt"]), body.get("status", agent["status"]),
            now(), agent_id,
        ),
    )
    add_log(conn, "update", f"Агент «{body.get('name', agent['name'])}» обновлён", agent_id=agent_id)
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.delete("/api/agents/<int:agent_id>")
def delete_agent(agent_id):
    conn = get_db()
    agent = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    if not agent:
        conn.close()
        return jsonify({"error": "Агент не найден"}), 404
    conn.execute("DELETE FROM agents WHERE id = ?", (agent_id,))
    add_log(conn, "delete", f"Агент «{agent['name']}» удалён", level="warning")
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.post("/api/agents/<int:agent_id>/run")
def run_agent(agent_id):
    conn = get_db()
    agent = conn.execute("SELECT * FROM agents WHERE id = ?", (agent_id,)).fetchone()
    if not agent:
        conn.close()
        return jsonify({"error": "Агент не найден"}), 404
    add_log(conn, "run", f"Агент «{agent['name']}» запущен (тестовый прогон)", agent_id=agent_id)
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ---------- База знаний ----------

@app.get("/api/documents")
def list_documents():
    conn = get_db()
    data = rows(conn, "SELECT * FROM documents ORDER BY id DESC")
    conn.close()
    return jsonify(data)


@app.post("/api/documents")
def create_document():
    body = request.get_json(force=True) or {}
    if not body.get("title"):
        return jsonify({"error": "Укажите название документа"}), 400
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO documents (title, section, content, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
        (
            body.get("title"), body.get("section", ""), body.get("content", ""),
            body.get("status", "active"), now(), now(),
        ),
    )
    doc_id = cur.lastrowid
    add_log(conn, "create", f"Документ «{body.get('title')}» добавлен")
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "id": doc_id}), 201


@app.put("/api/documents/<int:doc_id>")
def update_document(doc_id):
    body = request.get_json(force=True) or {}
    conn = get_db()
    doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        conn.close()
        return jsonify({"error": "Документ не найден"}), 404
    conn.execute(
        "UPDATE documents SET title=?, section=?, content=?, status=?, updated_at=? WHERE id=?",
        (
            body.get("title", doc["title"]), body.get("section", doc["section"]),
            body.get("content", doc["content"]), body.get("status", doc["status"]),
            now(), doc_id,
        ),
    )
    add_log(conn, "update", f"Документ «{body.get('title', doc['title'])}» обновлён")
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.delete("/api/documents/<int:doc_id>")
def delete_document(doc_id):
    conn = get_db()
    doc = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if not doc:
        conn.close()
        return jsonify({"error": "Документ не найден"}), 404
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    add_log(conn, "delete", f"Документ «{doc['title']}» удалён", level="warning")
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ---------- Пользователи ----------

@app.get("/api/users")
def list_users():
    conn = get_db()
    data = rows(conn, "SELECT * FROM users ORDER BY id DESC")
    conn.close()
    return jsonify(data)


@app.post("/api/users")
def create_user():
    body = request.get_json(force=True) or {}
    if not body.get("name"):
        return jsonify({"error": "Укажите имя пользователя"}), 400
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO users (name, email, role, active, created_at) VALUES (?, ?, ?, ?, ?)",
        (
            body.get("name"), body.get("email", ""), body.get("role", "viewer"),
            parse_active(body.get("active", 1)), now(),
        ),
    )
    user_id = cur.lastrowid
    add_log(conn, "create", f"Пользователь «{body.get('name')}» добавлен")
    conn.commit()
    conn.close()
    return jsonify({"ok": True, "id": user_id}), 201


@app.put("/api/users/<int:user_id>")
def update_user(user_id):
    body = request.get_json(force=True) or {}
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "Пользователь не найден"}), 404
    conn.execute(
        "UPDATE users SET name=?, email=?, role=?, active=? WHERE id=?",
        (
            body.get("name", user["name"]), body.get("email", user["email"]),
            body.get("role", user["role"]), parse_active(body.get("active", user["active"])),
            user_id,
        ),
    )
    add_log(conn, "update", f"Пользователь «{body.get('name', user['name'])}» обновлён")
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


@app.delete("/api/users/<int:user_id>")
def delete_user(user_id):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        conn.close()
        return jsonify({"error": "Пользователь не найден"}), 404
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    add_log(conn, "delete", f"Пользователь «{user['name']}» удалён", level="warning")
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ---------- Настройки ----------

@app.get("/api/settings")
def get_settings():
    conn = get_db()
    data = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM settings")}
    conn.close()
    return jsonify(data)


@app.post("/api/settings")
def save_settings():
    body = request.get_json(force=True) or {}
    conn = get_db()
    for key, value in body.items():
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


# ---------- Логи ----------

@app.get("/api/logs")
def list_logs():
    conn = get_db()
    data = rows(
        conn,
        """
        SELECT l.id, l.action, l.message, l.level, l.created_at, a.name AS agent_name
        FROM logs l
        LEFT JOIN agents a ON a.id = l.agent_id
        ORDER BY l.id DESC
        LIMIT 200
        """,
    )
    conn.close()
    return jsonify(data)


@app.post("/api/logs/clear")
def clear_logs():
    conn = get_db()
    conn.execute("DELETE FROM logs")
    conn.commit()
    conn.close()
    return jsonify({"ok": True})


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
