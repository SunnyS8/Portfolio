"use strict";

const viewTitles = {
  dashboard: "Дашборд",
  agents: "Агенты",
  documents: "База знаний",
  users: "Пользователи",
  logs: "Логи",
  settings: "Настройки",
};

const ENTITY_CONFIG = {
  agents: {
    title: "Агент",
    fields: [
      { key: "name", label: "Название", type: "text", required: true },
      { key: "role", label: "Роль", type: "text" },
      { key: "description", label: "Описание", type: "textarea" },
      { key: "model", label: "Модель", type: "text" },
      { key: "system_prompt", label: "Системный промпт", type: "textarea" },
      {
        key: "status", label: "Статус", type: "select",
        options: [
          { value: "active", label: "Активен" },
          { value: "inactive", label: "Неактивен" },
        ],
      },
    ],
  },
  documents: {
    title: "Документ",
    fields: [
      { key: "title", label: "Название", type: "text", required: true },
      { key: "section", label: "Раздел", type: "text" },
      { key: "content", label: "Содержание", type: "textarea" },
      {
        key: "status", label: "Статус", type: "select",
        options: [
          { value: "active", label: "Активен" },
          { value: "inactive", label: "Неактивен" },
        ],
      },
    ],
  },
  users: {
    title: "Пользователь",
    fields: [
      { key: "name", label: "Имя", type: "text", required: true },
      { key: "email", label: "Email", type: "email" },
      {
        key: "role", label: "Роль", type: "select",
        options: [
          { value: "admin", label: "Администратор" },
          { value: "manager", label: "Менеджер" },
          { value: "viewer", label: "Наблюдатель" },
        ],
      },
      {
        key: "active", label: "Статус", type: "select",
        options: [
          { value: "1", label: "Активен" },
          { value: "0", label: "Неактивен" },
        ],
      },
    ],
  },
};

const state = {
  view: "dashboard",
  agents: [],
  documents: [],
  users: [],
  logs: [],
  settings: {},
};

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

const API = {
  async request(method, url, body) {
    const options = { method, headers: {} };
    if (body !== undefined) {
      options.headers["Content-Type"] = "application/json";
      options.body = JSON.stringify(body);
    }
    const res = await fetch(url, options);
    if (!res.ok) {
      let message = `Ошибка ${res.status}`;
      try {
        const data = await res.json();
        if (data.error) message = data.error;
      } catch (e) {
        /* игнорируем */
      }
      throw new Error(message);
    }
    return res.json();
  },
  get(url) { return this.request("GET", url); },
  post(url, body) { return this.request("POST", url, body); },
  put(url, body) { return this.request("PUT", url, body); },
  del(url) { return this.request("DELETE", url); },
};

function toast(message, type = "success") {
  const container = $("#toast-container");
  const el = document.createElement("div");
  el.className = `toast ${type === "error" ? "toast-error" : ""}`;
  el.textContent = message;
  container.appendChild(el);
  requestAnimationFrame(() => el.classList.add("show"));
  setTimeout(() => {
    el.classList.remove("show");
    setTimeout(() => el.remove(), 300);
  }, 3000);
}

function openModal(title, bodyHtml, footerHtml) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = bodyHtml;
  $("#modal-footer").innerHTML = footerHtml || "";
  $("#modal-overlay").hidden = false;
}

function closeModal() {
  $("#modal-overlay").hidden = true;
  $("#modal-body").innerHTML = "";
  $("#modal-footer").innerHTML = "";
}

function fieldHtml(field, value) {
  const v = value ?? "";
  if (field.type === "textarea") {
    return `<textarea name="${field.key}" rows="3">${escapeHtml(v)}</textarea>`;
  }
  if (field.type === "select") {
    const options = field.options
      .map((o) => `<option value="${o.value}" ${String(v) === String(o.value) ? "selected" : ""}>${o.label}</option>`)
      .join("");
    return `<select name="${field.key}">${options}</select>`;
  }
  return `<input type="${field.type || "text"}" name="${field.key}" value="${escapeHtml(v)}" ${field.required ? "required" : ""}>`;
}

function openEntityModal(entity, item = {}) {
  const config = ENTITY_CONFIG[entity];
  const isEdit = item.id !== undefined;
  const body = config.fields
    .map((f) => `
      <label class="field">
        <span class="field-label">${f.label}${f.required ? " *" : ""}</span>
        ${fieldHtml(f, item[f.key])}
      </label>
    `)
    .join("");
  openModal(
    isEdit ? `Редактировать: ${config.title}` : `Добавить: ${config.title}`,
    body,
    `
      <button class="btn btn-secondary" id="modal-cancel">Отмена</button>
      <button class="btn btn-primary" id="modal-save">${isEdit ? "Сохранить" : "Добавить"}</button>
    `
  );
  $("#modal-cancel").onclick = closeModal;
  $("#modal-save").onclick = async () => {
    const data = {};
    $$("#modal-body [name]").forEach((el) => { data[el.name] = el.value; });
    try {
      if (isEdit) await API.put(`/api/${entity}/${item.id}`, data);
      else await API.post(`/api/${entity}`, data);
      toast(isEdit ? "Сохранено" : "Добавлено");
      closeModal();
      render();
    } catch (err) {
      toast(err.message, "error");
    }
  };
}

async function deleteEntity(entity, id, name) {
  if (!window.confirm(`Удалить «${name}»?`)) return;
  try {
    await API.del(`/api/${entity}/${id}`);
    toast("Удалено");
    render();
  } catch (err) {
    toast(err.message, "error");
  }
}

function statusBadge(status) {
  const active = String(status) === "1" || status === "active";
  return `<span class="badge ${active ? "badge-ok" : "badge-muted"}">${active ? "Активен" : "Неактивен"}</span>`;
}

function levelBadge(level) {
  const cls = level === "warning" ? "badge-warn" : level === "error" ? "badge-err" : "badge-info";
  return `<span class="badge ${cls}">${escapeHtml(level)}</span>`;
}

function logRow(log) {
  return `
    <tr>
      <td class="muted">${escapeHtml(log.created_at)}</td>
      <td>${escapeHtml(log.agent_name || "—")}</td>
      <td><code>${escapeHtml(log.action)}</code></td>
      <td>${escapeHtml(log.message)}</td>
      <td>${levelBadge(log.level)}</td>
    </tr>`;
}

function statCard(label, value, view) {
  return `
    <div class="stat-card" data-nav="${view}">
      <div class="stat-label">${label}</div>
      <div class="stat-value">${value}</div>
    </div>`;
}

async function renderDashboard(container) {
  const [stats, logs] = await Promise.all([API.get("/api/stats"), API.get("/api/logs")]);
  container.innerHTML = `
    <div class="stat-grid">
      ${statCard("Агенты", stats.agents, "agents")}
      ${statCard("Документы", stats.documents, "documents")}
      ${statCard("Пользователи", stats.users, "users")}
      ${statCard("Логи", stats.logs, "logs")}
    </div>
    <div class="card">
      <div class="card-header"><h3>Последние события</h3></div>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr><th>Время</th><th>Агент</th><th>Действие</th><th>Сообщение</th><th>Уровень</th></tr>
          </thead>
          <tbody>
            ${logs.slice(0, 10).map(logRow).join("") || `<tr><td colspan="5" class="empty">Пока пусто</td></tr>`}
          </tbody>
        </table>
      </div>
    </div>
  `;
}

async function renderAgents(container) {
  const agents = await API.get("/api/agents");
  state.agents = agents;
  container.innerHTML = `
    <div class="card">
      <div class="card-header">
        <h3>Агенты</h3>
        <button class="btn btn-primary" id="add-agent">+ Добавить агента</button>
      </div>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr><th>Название</th><th>Роль</th><th>Модель</th><th>Статус</th><th>Обновлён</th><th>Действия</th></tr>
          </thead>
          <tbody>
            ${agents.map((a) => `
              <tr>
                <td>
                  <strong>${escapeHtml(a.name)}</strong>
                  <div class="muted">${escapeHtml(a.description)}</div>
                </td>
                <td>${escapeHtml(a.role)}</td>
                <td><code>${escapeHtml(a.model)}</code></td>
                <td>${statusBadge(a.status)}</td>
                <td class="muted">${escapeHtml(a.updated_at)}</td>
                <td class="actions">
                  <button class="btn btn-sm btn-secondary" data-run="${a.id}" title="Тестовый запуск">▶</button>
                  <button class="btn btn-sm btn-secondary" data-edit="${a.id}">Изменить</button>
                  <button class="btn btn-sm btn-danger" data-del="${a.id}">Удалить</button>
                </td>
              </tr>
            `).join("") || `<tr><td colspan="6" class="empty">Агентов пока нет</td></tr>`}
          </tbody>
        </table>
      </div>
    </div>
  `;
  $("#add-agent").onclick = () => openEntityModal("agents", {});
  $$("[data-edit]", container).forEach((b) => {
    b.onclick = () => openEntityModal("agents", agents.find((a) => a.id == b.dataset.edit));
  });
  $$("[data-del]", container).forEach((b) => {
    b.onclick = () => {
      const agent = agents.find((a) => a.id == b.dataset.del);
      deleteEntity("agents", agent.id, agent.name);
    };
  });
  $$("[data-run]", container).forEach((b) => {
    b.onclick = async () => {
      try {
        await API.post(`/api/agents/${b.dataset.run}/run`);
        toast("Тестовый запуск записан в логи");
        render();
      } catch (err) {
        toast(err.message, "error");
      }
    };
  });
}

async function renderDocuments(container) {
  const documents = await API.get("/api/documents");
  state.documents = documents;
  container.innerHTML = `
    <div class="card">
      <div class="card-header">
        <h3>База знаний</h3>
        <button class="btn btn-primary" id="add-document">+ Добавить документ</button>
      </div>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr><th>Название</th><th>Раздел</th><th>Статус</th><th>Обновлён</th><th>Действия</th></tr>
          </thead>
          <tbody>
            ${documents.map((d) => `
              <tr>
                <td><strong>${escapeHtml(d.title)}</strong><div class="muted">${escapeHtml(d.content)}</div></td>
                <td>${escapeHtml(d.section)}</td>
                <td>${statusBadge(d.status)}</td>
                <td class="muted">${escapeHtml(d.updated_at)}</td>
                <td class="actions">
                  <button class="btn btn-sm btn-secondary" data-edit="${d.id}">Изменить</button>
                  <button class="btn btn-sm btn-danger" data-del="${d.id}">Удалить</button>
                </td>
              </tr>
            `).join("") || `<tr><td colspan="5" class="empty">Документов пока нет</td></tr>`}
          </tbody>
        </table>
      </div>
    </div>
  `;
  $("#add-document").onclick = () => openEntityModal("documents", {});
  $$("[data-edit]", container).forEach((b) => {
    b.onclick = () => openEntityModal("documents", documents.find((d) => d.id == b.dataset.edit));
  });
  $$("[data-del]", container).forEach((b) => {
    b.onclick = () => {
      const doc = documents.find((d) => d.id == b.dataset.del);
      deleteEntity("documents", doc.id, doc.title);
    };
  });
}

async function renderUsers(container) {
  const users = await API.get("/api/users");
  state.users = users;
  container.innerHTML = `
    <div class="card">
      <div class="card-header">
        <h3>Пользователи</h3>
        <button class="btn btn-primary" id="add-user">+ Добавить пользователя</button>
      </div>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr><th>Имя</th><th>Email</th><th>Роль</th><th>Статус</th><th>Действия</th></tr>
          </thead>
          <tbody>
            ${users.map((u) => `
              <tr>
                <td><strong>${escapeHtml(u.name)}</strong></td>
                <td>${escapeHtml(u.email)}</td>
                <td><code>${escapeHtml(u.role)}</code></td>
                <td>${statusBadge(u.active)}</td>
                <td class="actions">
                  <button class="btn btn-sm btn-secondary" data-edit="${u.id}">Изменить</button>
                  <button class="btn btn-sm btn-danger" data-del="${u.id}">Удалить</button>
                </td>
              </tr>
            `).join("") || `<tr><td colspan="5" class="empty">Пользователей пока нет</td></tr>`}
          </tbody>
        </table>
      </div>
    </div>
  `;
  $("#add-user").onclick = () => openEntityModal("users", {});
  $$("[data-edit]", container).forEach((b) => {
    b.onclick = () => openEntityModal("users", users.find((u) => u.id == b.dataset.edit));
  });
  $$("[data-del]", container).forEach((b) => {
    b.onclick = () => {
      const user = users.find((u) => u.id == b.dataset.del);
      deleteEntity("users", user.id, user.name);
    };
  });
}

async function renderLogs(container) {
  const logs = await API.get("/api/logs");
  state.logs = logs;
  container.innerHTML = `
    <div class="card">
      <div class="card-header">
        <h3>Логи</h3>
        <button class="btn btn-secondary" id="clear-logs">Очистить</button>
      </div>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr><th>Время</th><th>Агент</th><th>Действие</th><th>Сообщение</th><th>Уровень</th></tr>
          </thead>
          <tbody>
            ${logs.map(logRow).join("") || `<tr><td colspan="5" class="empty">Логов пока нет</td></tr>`}
          </tbody>
        </table>
      </div>
    </div>
  `;
  $("#clear-logs").onclick = async () => {
    if (!window.confirm("Очистить все логи?")) return;
    try {
      await API.post("/api/logs/clear");
      toast("Логи очищены");
      render();
    } catch (err) {
      toast(err.message, "error");
    }
  };
}

async function renderSettings(container) {
  const settings = await API.get("/api/settings");
  state.settings = settings;
  container.innerHTML = `
    <div class="card">
      <div class="card-header"><h3>Настройки</h3></div>
      <div class="card-body">
        <form id="settings-form" class="form">
          <label class="field">
            <span class="field-label">Модель по умолчанию</span>
            <input type="text" name="default_model" value="${escapeHtml(settings.default_model || "")}">
          </label>
          <label class="field">
            <span class="field-label">Temperature</span>
            <input type="number" step="0.1" name="temperature" value="${escapeHtml(settings.temperature || "0.3")}">
          </label>
          <label class="field">
            <span class="field-label">Max tokens</span>
            <input type="number" name="max_tokens" value="${escapeHtml(settings.max_tokens || "2000")}">
          </label>
          <label class="field">
            <span class="field-label">API ключ (хранится локально)</span>
            <input type="password" name="api_key" value="${escapeHtml(settings.api_key || "")}" placeholder="не задан">
          </label>
          <button class="btn btn-primary" type="submit">Сохранить</button>
        </form>
      </div>
    </div>
  `;
  $("#settings-form").onsubmit = async (e) => {
    e.preventDefault();
    const data = {};
    $$("#settings-form [name]").forEach((el) => { data[el.name] = el.value; });
    try {
      await API.post("/api/settings", data);
      toast("Настройки сохранены");
    } catch (err) {
      toast(err.message, "error");
    }
  };
}

async function render() {
  const container = $("#view");
  container.innerHTML = `<div class="loading">Загрузка…</div>`;
  try {
    const view = state.view;
    if (view === "dashboard") await renderDashboard(container);
    else if (view === "agents") await renderAgents(container);
    else if (view === "documents") await renderDocuments(container);
    else if (view === "users") await renderUsers(container);
    else if (view === "logs") await renderLogs(container);
    else if (view === "settings") await renderSettings(container);
  } catch (err) {
    container.innerHTML = `<div class="error-box">${escapeHtml(err.message)}</div>`;
  }
}

function setView(view) {
  state.view = view;
  $$(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  $("#view-title").textContent = viewTitles[view] || view;
  render();
}

function init() {
  $$(".nav-item").forEach((b) => {
    b.onclick = () => setView(b.dataset.view);
  });
  $("#modal-close").onclick = closeModal;
  $("#modal-overlay").addEventListener("click", (e) => {
    if (e.target.id === "modal-overlay") closeModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("#modal-overlay").hidden) closeModal();
  });
  $("#view").addEventListener("click", (e) => {
    const nav = e.target.closest("[data-nav]");
    if (nav) setView(nav.dataset.nav);
  });
  setView("dashboard");
}

document.addEventListener("DOMContentLoaded", init);
