/* PetCare — ЛР2. Модуль фиксации событий: пишет действия пользователя в лог-файл
   (форматы JSONL, CSV, PLAIN TEXT по заданию). Подключается на всех экранах прототипа. */
(function () {
  "use strict";

  const STORAGE_LOG = "pc2_log";
  const STORAGE_ACTOR = "pc2_actor";
  const STORAGE_SESSION = "pc2_session";
  const STORAGE_TASK = "pc2_task";

  const TASKS = {
    S1: "Сценарий 1. Владелец: оформить заказ на выгул с онлайн-оплатой",
    S2: "Сценарий 2. Исполнитель: принять заказ и отметить выполнение",
    S3: "Сценарий 3. Поддержка: обработать обращение и зафиксировать решение",
    S4: "Сценарий 4. Администратор: запись в справочник и верификация"
  };

  const $ = (sel, scope = document) => scope.querySelector(sel);
  const $$ = (sel, scope = document) => Array.from(scope.querySelectorAll(sel));

  function safeStorage(kind) {
    try {
      const store = kind === "local" ? window.localStorage : window.sessionStorage;
      store.getItem("probe");
      return store;
    } catch (error) {
      return null;
    }
  }
  const localStore = safeStorage("local");
  const sessionStore = safeStorage("session");

  function readJSON(store, key, fallback) {
    if (!store) return fallback;
    try {
      const raw = store.getItem(key);
      return raw ? JSON.parse(raw) : fallback;
    } catch (error) {
      return fallback;
    }
  }
  function writeJSON(store, key, value) {
    if (!store) return;
    try { store.setItem(key, JSON.stringify(value)); } catch (error) { /* демо продолжает работать */ }
  }

  /* ---------- сессия и пользователь ---------- */
  let sessionId = sessionStore ? sessionStore.getItem(STORAGE_SESSION) : null;
  if (!sessionId) {
    sessionId = "sess_" + Math.random().toString(36).slice(2, 8) + String(Date.now() % 100000).padStart(5, "0");
    if (sessionStore) { try { sessionStore.setItem(STORAGE_SESSION, sessionId); } catch (error) { /* no-op */ } }
  }

  function pageName() {
    const file = (window.location.pathname.split("/").pop() || "index.html").toLowerCase();
    return file || "index.html";
  }

  function defaultActor() {
    const user = readJSON(sessionStore, "petcare_user", null);
    const page = pageName();
    const map = {
      "index.html": { id: "guest", role: "guest" },
      "owner.html": { id: "u_owner", role: "owner" },
      "executor.html": { id: "u_executor", role: "executor" },
      "support.html": { id: "u_support", role: "support" },
      "admin.html": { id: "u_admin", role: "admin" },
      "analysis.html": { id: "experimenter", role: "experimenter" }
    };
    const base = map[page] || { id: "guest", role: "guest" };
    if (user && user.name) base.name = user.name;
    return base;
  }
  let actor = Object.assign(defaultActor(), readJSON(localStore, STORAGE_ACTOR, {}));

  /* ---------- журнал ---------- */
  let events = readJSON(localStore, STORAGE_LOG, []);
  let currentTask = readJSON(localStore, STORAGE_TASK, "");

  function viewName() {
    return (window.location.hash || "").replace("#", "") || ($("[data-view].is-active") ? $("[data-view].is-active").dataset.view : "") || "";
  }

  function nowISO() {
    return new Date().toISOString();
  }

  function push(action, objectType, objectId, outcome, changes, extraContext) {
    const context = Object.assign({
      ip: "192.168.1.10",
      user_agent: (navigator.userAgent || "demo").slice(0, 80),
      correlation_id: sessionId,
      task: currentTask || undefined,
      page: pageName(),
      view: viewName() || undefined
    }, extraContext || {});
    const record = {
      timestamp: nowISO(),
      actor_id: actor.id,
      actor_role: actor.role,
      action: action,
      object_type: objectType,
      object_id: objectId,
      outcome: outcome || "success",
      changes: changes && Object.keys(changes).length ? changes : null,
      context: context
    };
    events.push(record);
    if (events.length > 4000) events = events.slice(-4000);
    writeJSON(localStore, STORAGE_LOG, events);
    renderWidget();
    return record;
  }

  /* ---------- семантическая классификация кликов ---------- */
  function describeElement(element) {
    if (!element) return null;
    const tag = element.tagName.toLowerCase();
    const id = element.id || element.getAttribute("name") || "";
    const text = (element.textContent || element.value || "").trim().replace(/\s+/g, " ").slice(0, 40);
    return { tag, id, text };
  }

  function classifyClick(element) {
    const target = element.closest("[data-login-code], [data-order-service], [data-accept-order], [data-feed-detail], " +
      "[data-verify-approve], [data-verify-reject], [data-case-id], [data-support-filter], [data-open], [data-close], " +
      "[data-demo-action], [data-tab], [data-view-link], #to-payment, #pay-submit, #complete-order, #case-reply-btn, " +
      "#case-apply, #case-escalate, #block-user-btn, #warn-user-btn, #add-service, #detail-accept, a, button, input[type=submit]");
    if (!target) return null;

    const get = (sel) => target.getAttribute(sel);
    if (target.hasAttribute("data-login-code")) {
      return { action: "login_select_account", objectType: "account", objectId: "code_" + get("data-login-code") };
    }
    if (target.hasAttribute("data-order-service")) {
      return {
        action: "order_service_click",
        objectType: "service",
        objectId: String(get("data-order-service") || "service"),
        changes: { service: get("data-order-service"), provider: get("data-order-provider"), price: get("data-order-price") }
      };
    }
    if (target.hasAttribute("data-feed-detail")) {
      return { action: "open_order_details", objectType: "order", objectId: String(get("data-detail-id") || get("data-feed-detail")) };
    }
    if (target.hasAttribute("data-accept-order")) {
      return { action: "accept_order", objectType: "order", objectId: String(get("data-accept-order")) };
    }
    if (target.id === "complete-order") return { action: "complete_order", objectType: "order", objectId: "№128" };
    if (target.id === "detail-accept") return { action: "accept_order", objectType: "order", objectId: "№128" };
    if (target.hasAttribute("data-case-id")) {
      return { action: "select_case", objectType: "case", objectId: String(get("data-case-id")) };
    }
    if (target.hasAttribute("data-support-filter")) {
      return { action: "filter_queue", objectType: "queue_filter", objectId: String(get("data-support-filter")) };
    }
    if (target.id === "case-reply-btn") return { action: "send_reply", objectType: "case", objectId: currentCaseId() };
    if (target.id === "case-apply") return { action: "apply_decision", objectType: "case", objectId: currentCaseId() };
    if (target.id === "case-escalate") return { action: "escalate_case", objectType: "case", objectId: currentCaseId() };
    if (target.id === "to-payment") return { action: "go_to_payment", objectType: "order_form", objectId: "order-modal" };
    if (target.id === "pay-submit") return { action: "payment_click", objectType: "payment_form", objectId: "payment-modal" };
    if (target.hasAttribute("data-verify-approve")) {
      const item = target.closest(".verification-item");
      const nameNode = item ? item.querySelector("[data-verify-name]") : null;
      return { action: "approve_verification", objectType: "verification", objectId: nameNode ? nameNode.textContent.trim() : "заявка" };
    }
    if (target.hasAttribute("data-verify-reject")) {
      const item = target.closest(".verification-item");
      const nameNode = item ? item.querySelector("[data-verify-name]") : null;
      return { action: "reject_verification", objectType: "verification", objectId: nameNode ? nameNode.textContent.trim() : "заявка" };
    }
    if (target.id === "block-user-btn") return { action: "open_block_modal", objectType: "user", objectId: String(get("data-user-id") || "выбранный") };
    if (target.id === "warn-user-btn") return { action: "warn_user", objectType: "user", objectId: "выбранный" };
    if (target.id === "add-service") return { action: "open_service_modal", objectType: "service_form", objectId: "service-modal" };
    if (target.hasAttribute("data-open")) {
      return { action: "open_modal", objectType: "modal", objectId: String(get("data-open") || "") };
    }
    if (target.hasAttribute("data-close")) {
      return { action: "close_modal", objectType: "modal", objectId: (target.closest(".modal") || {}).id || "" };
    }
    if (target.hasAttribute("data-demo-action")) {
      return { action: "demo_action", objectType: "element", objectId: (describeElement(target) || {}).text || "" };
    }
    if (target.hasAttribute("data-tab")) {
      return { action: "switch_tab", objectType: "tab", objectId: String(get("data-tab")) };
    }
    if (target.hasAttribute("data-view-link")) return null; /* переход зафиксирует hashchange */
    const desc = describeElement(target);
    return { action: "click", objectType: desc.tag === "a" ? "link" : "button", objectId: desc.text || desc.id || desc.tag };
  }

  function currentCaseId() {
    const selected = $("[data-case-id].is-selected");
    return selected ? selected.getAttribute("data-case-id") : "T-339";
  }

  /* ---------- глобальные слушатели ---------- */
  document.addEventListener("click", (event) => {
    if (event.target.closest("#log-widget")) {
      const button = event.target.closest("[data-log-start]");
      if (button) {
        const value = ($("[data-log-task]") || {}).value || currentTask;
        if (value && TASKS[value]) {
          currentTask = value;
          if (localStore) { try { localStore.setItem(STORAGE_TASK, JSON.stringify(value)); } catch (error) { /* no-op */ } }
          push("task_start", "task", value, "success", null, { task: value, task_title: TASKS[value] });
          collapseWidget();
          renderWidget();
        }
        return;
      }
      const stop = event.target.closest("[data-log-stop]");
      if (stop) {
        const task = currentTask;
        push("task_end", "task", task || "—", "success", null, { task: task || undefined, task_title: task ? TASKS[task] : undefined });
        if (task) saveSummary(task);
        currentTask = "";
        if (localStore) { try { localStore.removeItem(STORAGE_TASK); } catch (error) { /* no-op */ } }
        collapseWidget();
        renderWidget();
        return;
      }
      const dl = event.target.closest("[data-log-download]");
      if (dl) {
        const format = dl.getAttribute("data-log-download");
        download(format);
        push("log_download", "logfile", format, "success");
        return;
      }
      const clear = event.target.closest("[data-log-clear]");
      if (clear) {
        events = [];
        writeJSON(localStore, STORAGE_LOG, events);
        renderWidget();
        return;
      }
      return; /* служебные клики панели в журнал не пишем */
    }
    const info = classifyClick(event.target);
    if (!info) return;
    push(info.action, info.objectType, info.objectId, "success", info.changes);
  }, true);

  document.addEventListener("submit", (event) => {
    const form = event.target;
    if (!form || form.closest("#log-widget")) return;
    const changes = {};
    $$("input, select, textarea", form).forEach((field) => {
      if (!field.name && !field.id) return;
      const key = field.name || field.id;
      if (field.type === "password") { changes[key] = "***"; return; }
      if (field.type === "checkbox") { changes[key] = field.checked; return; }
      if (field.type === "radio") { if (field.checked) changes[key] = field.value; return; }
      const value = String(field.value || "").trim();
      if (value) changes[key] = value.slice(0, 60);
    });
    const formId = form.id || "form";
    const semantic = {
      "payment-form": "payment_submit",
      "record-form": "record_submit",
      "service-form": "service_submit",
      "payout-form": "payout_request",
      "block-form": "block_user",
      "reject-form": "reject_submit",
      "verify-form": "documents_submit",
      "login-form": "login_submit"
    }[formId] || "form_submit";
    push(semantic, "form", formId, "success", changes);
  }, true);

  document.addEventListener("change", (event) => {
    const field = event.target;
    if (!field || field.closest("#log-widget")) return;
    if (!(field.matches("input, select, textarea"))) return;
    const key = field.id || field.name || "field";
    let value;
    if (field.type === "radio") { value = field.value; }
    else if (field.type === "checkbox") { value = field.checked; }
    else if (field.type === "password") { return; }
    else { value = String(field.value || "").trim().slice(0, 60); }
    const semantic = field.name === "decision" ? "select_decision" : "set_field";
    push(semantic, field.tagName.toLowerCase(), key, "success", { field: key, value: value });
  }, true);

  window.addEventListener("hashchange", () => {
    push("open_view", "view", viewName() || "—", "success");
  });

  window.addEventListener("pagehide", () => {
    writeJSON(localStore, STORAGE_LOG, events);
  });

  /* ---------- итоги по заданиям ---------- */
  function saveSummary(task) {
    const scoped = events.filter((item) => (item.context || {}).task === task && (item.action === "task_start" || item.action === "task_end"));
    const lastStart = scoped.filter((item) => item.action === "task_start").pop();
    const lastEnd = scoped.filter((item) => item.action === "task_end").pop();
    if (!lastStart || !lastEnd) return;
    const results = readJSON(localStore, "pc2_results", []);
    results.push({
      session_id: sessionId,
      actor_id: actor.id,
      actor_role: actor.role,
      task: task,
      started: lastStart.timestamp,
      finished: lastEnd.timestamp,
      duration_s: Number(((new Date(lastEnd.timestamp) - new Date(lastStart.timestamp)) / 1000).toFixed(2))
    });
    writeJSON(localStore, "pc2_results", results);
  }

  /* ---------- выгрузка лог-файла ---------- */
  function csvCell(value) {
    const text = value === null || value === undefined ? "" : String(value);
    return '"' + text.replace(/"/g, '""') + '"';
  }
  function toJSONL() {
    return events.map((item) => JSON.stringify(item)).join("\n");
  }
  function toCSV() {
    const head = ["timestamp", "actor_id", "actor_role", "action", "object_type", "object_id", "outcome", "changes", "context"];
    const rows = events.map((item) => [
      item.timestamp, item.actor_id, item.actor_role, item.action, item.object_type,
      item.object_id, item.outcome,
      item.changes ? JSON.stringify(item.changes) : "",
      item.context ? JSON.stringify(item.context) : ""
    ].map(csvCell).join(","));
    return [head.join(","), ...rows].join("\r\n");
  }
  function toPlainText() {
    return events.map((item) => {
      const ctx = item.context || {};
      const lines = [
        item.timestamp,
        "actor=" + item.actor_id,
        "role=" + item.actor_role,
        "action=" + item.action,
        "object=" + item.object_type + ":" + (item.object_id || ""),
        "outcome=" + item.outcome
      ];
      if (item.changes) {
        Object.keys(item.changes).forEach((key) => {
          const value = item.changes[key];
          lines.push('change.' + key + "=" + (typeof value === "object" ? JSON.stringify(value) : value));
        });
      }
      lines.push("ip=" + (ctx.ip || ""));
      lines.push('ua="' + (ctx.user_agent || "") + '"');
      lines.push("corr=" + (ctx.correlation_id || ""));
      if (ctx.task) lines.push("task=" + ctx.task);
      return lines.join(" ") + "\r\n";
    }).join("\r\n");
  }
  function download(format) {
    const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
    const base = "petcare_log_" + actor.id + "_" + stamp;
    const map = {
      jsonl: { text: toJSONL(), mime: "application/x-ndjson", ext: "jsonl" },
      csv: { text: toCSV(), mime: "text/csv", ext: "csv" },
      txt: { text: toPlainText(), mime: "text/plain", ext: "txt" }
    };
    const item = map[format];
    if (!item) return;
    try {
      const blob = new Blob([item.text], { type: item.mime + ";charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = base + "." + item.ext;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch (error) {
      window.petcareStatus && window.petcareStatus("Выгрузка лога недоступна в этом браузере.", "error");
    }
  }

  /* ---------- панель журнала ---------- */
  let widget = null;
  function buildWidget() {
    if ($("#log-widget")) { widget = $("#log-widget"); return; }
    widget = document.createElement("aside");
    widget.id = "log-widget";
    widget.className = "log-widget";
    widget.innerHTML = [
      '<button type="button" class="log-widget__toggle" data-log-toggle>',
      '<i class="icon i-history" aria-hidden="true"></i><span>Журнал ЛР2</span>',
      '<span class="log-widget__count" data-log-count>0</span></button>',
      '<div class="log-widget__panel" data-log-panel hidden>',
      '<div class="log-widget__title">Модуль фиксации событий</div>',
      '<dl class="log-widget__meta">',
      '<div><dt>Сессия</dt><dd data-log-session>' + sessionId + '</dd></div>',
      '<div><dt>Пользователь</dt><dd data-log-actor>' + actor.id + ' · ' + actor.role + '</dd></div>',
      '<div><dt>Событий</dt><dd data-log-events>0</dd></div>',
      '</dl>',
      '<label class="log-widget__label" for="log-task">Тестовое задание</label>',
      '<select class="select select--sm" id="log-task" data-log-task>',
      '<option value="">— не выбрано —</option>',
      Object.keys(TASKS).map((key) => '<option value="' + key + '">' + TASKS[key] + '</option>').join(""),
      '</select>',
      '<div class="log-widget__row">',
      '<button type="button" class="btn btn--primary btn--sm" data-log-start>Начать</button>',
      '<button type="button" class="btn btn--secondary btn--sm" data-log-stop>Завершить</button>',
      '</div>',
      '<div class="log-widget__row">',
      '<button type="button" class="btn btn--ghost btn--sm" data-log-download="jsonl">JSONL</button>',
      '<button type="button" class="btn btn--ghost btn--sm" data-log-download="csv">CSV</button>',
      '<button type="button" class="btn btn--ghost btn--sm" data-log-download="txt">TXT</button>',
      '<button type="button" class="btn btn--ghost btn--sm" data-log-clear>Очистить</button>',
      '</div>',
      '<a class="log-widget__link" href="analysis.html">Анализ лог-файла →</a>',
      '<div class="log-widget__task" data-log-taskinfo>задание не выбрано</div>',
      '</div>'
    ].join("");
    document.body.appendChild(widget);
    const toggle = $("[data-log-toggle]", widget);
    toggle.addEventListener("click", () => {
      const panel = $("[data-log-panel]", widget);
      panel.hidden = !panel.hidden;
      widget.classList.toggle("is-open", !panel.hidden);
    });
    renderWidget();
  }

  function collapseWidget() {
    if (!widget) return;
    const panel = $("[data-log-panel]", widget);
    if (panel) panel.hidden = true;
    widget.classList.remove("is-open");
  }

  function renderWidget() {
    if (!widget || !document.body.contains(widget)) { buildWidget(); return; }
    const count = $("[data-log-count]", widget);
    const evCount = $("[data-log-events]", widget);
    const taskInfo = $("[data-log-taskinfo]", widget);
    const session = $("[data-log-session]", widget);
    const actorNode = $("[data-log-actor]", widget);
    const select = $("[data-log-task]", widget);
    if (count) count.textContent = String(events.length);
    if (evCount) evCount.textContent = String(events.length);
    if (session) session.textContent = sessionId;
    if (actorNode) actorNode.textContent = actor.id + " · " + actor.role;
    if (select && select.value !== currentTask) select.value = currentTask;
    if (taskInfo) {
      taskInfo.textContent = currentTask
        ? "идёт: " + TASKS[currentTask] + " · событий в задании: " + events.filter((item) => (item.context || {}).task === currentTask).length
        : "задание не выбрано";
    }
  }

  /* ---------- стили панели ---------- */
  const style = document.createElement("style");
  style.textContent = [
    ".log-widget{position:fixed;left:16px;bottom:52px;z-index:1200;font-family:inherit}",
    ".log-widget__toggle{display:inline-flex;align-items:center;gap:8px;padding:8px 14px;border-radius:999px;",
    "border:1px solid rgba(15,23,42,.15);background:#0f172a;color:#fff;cursor:pointer;font-size:13px;box-shadow:0 8px 24px rgba(15,23,42,.25)}",
    ".log-widget__count{background:rgba(255,255,255,.18);border-radius:999px;padding:1px 8px;font-variant-numeric:tabular-nums}",
    ".log-widget__panel{margin-top:8px;width:300px;background:#fff;border:1px solid rgba(15,23,42,.12);border-radius:14px;",
    "padding:14px;box-shadow:0 16px 40px rgba(15,23,42,.22);display:grid;gap:8px}",
    ".log-widget__title{font-weight:700;font-size:13px}",
    ".log-widget__meta{display:grid;gap:4px;margin:0;font-size:12px}",
    ".log-widget__meta div{display:flex;justify-content:space-between;gap:8px}",
    ".log-widget__meta dt{color:#64748b}.log-widget__meta dd{margin:0;font-variant-numeric:tabular-nums;text-align:right;max-width:170px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}",
    ".log-widget__label{font-size:12px;color:#64748b}",
    ".log-widget__row{display:flex;gap:6px;flex-wrap:wrap}",
    ".log-widget__link{font-size:12px;color:#2f6f9f;text-decoration:none}",
    ".log-widget__link:hover{text-decoration:underline}",
    ".log-widget__task{font-size:11px;color:#475569;border-top:1px dashed rgba(15,23,42,.15);padding-top:6px}"
  ].join("");
  document.head.appendChild(style);

  /* ---------- публичный API ---------- */
  window.petcareLog = {
    event: push,
    dump: () => events.slice(),
    dumpJSONL: () => toJSONL(),
    dumpCSV: () => toCSV(),
    session: () => sessionId,
    actor: () => actor,
    results: () => readJSON(localStore, "pc2_results", []),
    clear: () => { events = []; writeJSON(localStore, STORAGE_LOG, events); }
  };

  /* ---------- стартовая запись ---------- */
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { buildWidget(); push("page_view", "page", pageName(), "success"); });
  } else {
    buildWidget();
    push("page_view", "page", pageName(), "success");
  }
})();
