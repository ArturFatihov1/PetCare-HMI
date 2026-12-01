/* PetCare — ЛР2. Модуль анализа лог-файла: поэтапное время сценариев и сравнение с GOMS */
(function () {
  "use strict";

  const $ = (sel, scope = document) => scope.querySelector(sel);
  const $$ = (sel, scope = document) => Array.from(scope.querySelectorAll(sel));

  /* ---------- сценарии: шаги, триггеры и теоретическое время GOMS (с) ---------- */
  function matches(event, rule) {
    if (rule.action && event.action !== rule.action) return false;
    if (rule.object_id && String(event.object_id || "") !== rule.object_id) return false;
    if (rule.object_in && String(event.object_id || "").indexOf(rule.object_in) === -1) return false;
    if (rule.changes_value && (!event.changes || String(event.changes.value || "") !== rule.changes_value)) return false;
    if (rule.changes_in) {
      const text = event.changes ? JSON.stringify(event.changes) : "";
      if (text.indexOf(rule.changes_in) === -1) return false;
    }
    return true;
  }

  const SCENARIOS = [
    {
      id: "S1",
      title: "Сценарий 1 · Владелец: заказ выгула с онлайн-оплатой",
      steps: [
        { n: 1, name: "Вход владельцем (демо-аккаунт 1)", goms: 3.10, rules: [{ action: "login_select_account", object_id: "code_1" }] },
        { n: 2, name: "Выбор услуги «Выгул собаки» в каталоге", goms: 3.10, rules: [{ action: "order_service_click", object_in: "Выгул" }] },
        { n: 3, name: "Указание даты выгула (выбор из календаря)", goms: 1.90, rules: [{ action: "set_field", object_id: "order-date" }] },
        { n: 4, name: "Переход к оплате", goms: 1.90, rules: [{ action: "go_to_payment" }] },
        { n: 5, name: "Оплата заказа", goms: 3.10, rules: [{ action: "payment_submit" }] },
        { n: 6, name: "Контроль заказа в «Мои заказы» и завершение", goms: 3.10, rules: [{ action: "task_end" }] }
      ]
    },
    {
      id: "S2",
      title: "Сценарий 2 · Исполнитель: принять заказ и отметить выполнение",
      steps: [
        { n: 1, name: "Вход исполнителем (демо-аккаунт 2)", goms: 3.10, rules: [{ action: "login_select_account", object_id: "code_2" }] },
        { n: 2, name: "Открытие деталей заказа №128 из ленты", goms: 3.10, rules: [{ action: "open_order_details", object_in: "128" }] },
        { n: 3, name: "Принятие заказа", goms: 3.10, rules: [{ action: "accept_order" }] },
        { n: 4, name: "Отметка выполнения заказа", goms: 3.10, rules: [{ action: "complete_order" }] },
        { n: 5, name: "Завершение задания", goms: 3.10, rules: [{ action: "task_end" }] }
      ]
    },
    {
      id: "S3",
      title: "Сценарий 3 · Поддержка: обработать обращение T-339",
      steps: [
        { n: 1, name: "Вход оператором поддержки (демо-аккаунт 3)", goms: 3.10, rules: [{ action: "login_select_account", object_id: "code_3" }] },
        { n: 2, name: "Выбор обращения T-339 в очереди", goms: 3.10, rules: [{ action: "select_case", object_id: "T-339" }] },
        { n: 3, name: "Набор ответа клиенту (32 символа)", goms: 10.46, rules: [{ action: "set_field", object_id: "case-reply" }] },
        { n: 4, name: "Отправка ответа", goms: 1.90, rules: [{ action: "send_reply" }] },
        { n: 5, name: "Выбор решения «полный возврат»", goms: 3.10, rules: [{ action: "select_decision", changes_value: "full" }] },
        { n: 6, name: "Применение решения", goms: 3.10, rules: [{ action: "apply_decision" }] },
        { n: 7, name: "Завершение задания", goms: 3.10, rules: [{ action: "task_end" }] }
      ]
    },
    {
      id: "S4",
      title: "Сценарий 4 · Администратор: справочник и верификация",
      steps: [
        { n: 1, name: "Вход администратором (демо-аккаунт 4)", goms: 3.10, rules: [{ action: "login_select_account", object_id: "code_4" }] },
        { n: 2, name: "Открытие формы добавления записи", goms: 1.90, rules: [{ action: "open_modal", object_id: "#record-modal" }] },
        { n: 3, name: "Ввод названия «Груминг кошек» (13 символов)", goms: 5.14, rules: [{ action: "set_field", object_id: "record-name" }] },
        { n: 4, name: "Выбор категории «Груминг»", goms: 1.90, rules: [{ action: "set_field", object_id: "record-category" }] },
        { n: 5, name: "Ввод цены 900", goms: 2.34, rules: [{ action: "set_field", object_id: "record-price" }] },
        { n: 6, name: "Сохранение записи", goms: 1.90, rules: [{ action: "record_submit" }] },
        { n: 7, name: "Переход к разделу «Верификация»", goms: 1.90, rules: [{ action: "open_view", object_id: "verification" }] },
        { n: 8, name: "Одобрение заявки «Петрова Анна»", goms: 3.10, rules: [{ action: "approve_verification" }] },
        { n: 9, name: "Завершение задания", goms: 3.10, rules: [{ action: "task_end" }] }
      ]
    }
  ];

  /* ---------- загрузка журнала ---------- */
  let events = [];

  function fromStorage() {
    const log = window.petcareLog ? window.petcareLog.dump() : [];
    return log.slice();
  }

  function parseCSV(text) {
    const rows = [];
    let row = [];
    let cell = "";
    let inQuotes = false;
    for (let i = 0; i < text.length; i += 1) {
      const ch = text[i];
      if (inQuotes) {
        if (ch === '"') {
          if (text[i + 1] === '"') { cell += '"'; i += 1; }
          else inQuotes = false;
        } else cell += ch;
      } else if (ch === '"') inQuotes = true;
      else if (ch === ",") { row.push(cell); cell = ""; }
      else if (ch === "\n" || ch === "\r") {
        if (ch === "\r" && text[i + 1] === "\n") i += 1;
        row.push(cell); cell = "";
        if (row.some((value) => value !== "")) rows.push(row);
        row = [];
      } else cell += ch;
    }
    if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
    if (!rows.length) return [];
    const head = rows[0];
    return rows.slice(1).map((cells) => {
      const record = {};
      head.forEach((key, index) => { record[key.trim()] = cells[index]; });
      let changes = null;
      let context = {};
      try { changes = record.changes ? JSON.parse(record.changes) : null; } catch (error) { changes = null; }
      try { context = record.context ? JSON.parse(record.context) : {}; } catch (error) { context = {}; }
      return {
        timestamp: record.timestamp,
        actor_id: record.actor_id,
        actor_role: record.actor_role,
        action: record.action,
        object_type: record.object_type,
        object_id: record.object_id,
        outcome: record.outcome,
        changes: changes,
        context: context
      };
    });
  }

  function loadFiles(fileList) {
    const pending = Array.from(fileList).map((file) => {
      return new Promise((resolve) => {
        const reader = new FileReader();
        reader.onload = () => {
          const text = String(reader.result || "");
          const parsed = text.trimStart().startsWith("{")
            ? text.split(/\r?\n/).filter((line) => line.trim().startsWith("{")).map((line) => {
                try { return JSON.parse(line); } catch (error) { return null; }
              }).filter(Boolean)
            : parseCSV(text);
          resolve(parsed);
        };
        reader.onerror = () => resolve([]);
        reader.readAsText(file, "utf-8");
      });
    });
    return Promise.all(pending).then((chunks) => {
      const extra = [].concat(...chunks);
      const seen = new Set(events.map((item) => item.timestamp + item.action + item.object_id));
      extra.forEach((item) => {
        const key = item.timestamp + item.action + item.object_id;
        if (!seen.has(key)) { events.push(item); seen.add(key); }
      });
      render();
    });
  }

  /* ---------- разбор выполненных заданий ---------- */
  function extractRuns() {
    const runs = [];
    const open = {};
    events
      .slice()
      .sort((a, b) => new Date(a.timestamp) - new Date(b.timestamp))
      .forEach((event) => {
        const task = (event.context || {}).task || (event.action === "task_start" || event.action === "task_end" ? null : undefined);
        if (event.action === "task_start" && task) {
          open[task + "|" + event.context.correlation_id] = {
            task: task,
            session: event.context.correlation_id,
            actor: event.actor_id,
            role: event.actor_role,
            start: new Date(event.timestamp),
            startISO: event.timestamp,
            events: [event]
          };
        } else if (event.action === "task_end" && task) {
          const key = task + "|" + event.context.correlation_id;
          const run = open[key];
          if (run) {
            run.end = new Date(event.timestamp);
            run.endISO = event.timestamp;
            run.total = (run.end - run.start) / 1000;
            runs.push(run);
            delete open[key];
          }
        } else if (task && open[task + "|" + (event.context.correlation_id || "")]) {
          open[task + "|" + event.context.correlation_id].events.push(event);
        }
      });
    return runs;
  }

  function stepTimes(run, scenario) {
    const times = [];
    let cursor = run.start.getTime();
    scenario.steps.forEach((step, index) => {
      const found = run.events.find((event) => {
        const t = new Date(event.timestamp).getTime();
        return t >= cursor && step.rules.some((rule) => matches(event, rule));
      });
      if (found) {
        const t = new Date(found.timestamp).getTime();
        times.push({ n: step.n, name: step.name, goms: step.goms, fact: (t - cursor) / 1000 });
        cursor = t;
      } else {
        times.push({ n: step.n, name: step.name, goms: step.goms, fact: null });
      }
      void index;
    });
    return times;
  }

  function fmt(value, digits) {
    if (value === null || value === undefined || Number.isNaN(value)) return "—";
    return value.toFixed(digits === undefined ? 2 : digits).replace(".", ",");
  }

  function esc(value) {
    return String(value).replace(/[&<>"]/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  }

  /* ---------- отрисовка ---------- */
  function render() {
    const runs = extractRuns();
    const sessions = new Set(runs.map((run) => run.session));
    const users = new Set(runs.map((run) => run.actor));

    $("#stat-events").textContent = String(events.length);
    $("#stat-sessions").textContent = String(sessions.size || (events.length ? 1 : 0));
    $("#stat-users").textContent = String(users.size);
    $("#stat-runs").textContent = String(runs.length);
    $("#raw-note").textContent = events.length + " записей";

    renderRaw();
    renderSummary(runs);
    renderSteps(runs);
  }

  function renderRaw() {
    const target = $("#raw-table");
    const recent = events.slice(-200).reverse();
    if (!recent.length) {
      target.innerHTML = '<div class="panel__body panel__body--flush"><p class="panel__foot">Журнал пуст: выполните тестовые задания или загрузите лог-файл.</p></div>';
      return;
    }
    let prev = null;
    const rows = recent.map((event) => {
      const t = new Date(event.timestamp);
      const delta = prev ? (t - prev) / 1000 : null;
      prev = t;
      return [
        "<tr>",
        '<td class="num muted-cell">' + esc(event.timestamp.slice(11, 23)) + "</td>",
        "<td>" + esc(event.actor_id) + "</td>",
        "<td>" + esc(event.action) + "</td>",
        "<td>" + esc(event.object_type + ":" + (event.object_id || "")) + "</td>",
        "<td>" + esc((event.context || {}).task || "—") + "</td>",
        '<td class="num">' + (delta === null ? "—" : fmt(delta)) + "</td>",
        "</tr>"
      ].join("");
    }).join("");
    target.innerHTML = [
      '<table class="table">',
      "<thead><tr><th>Время</th><th>Пользователь</th><th>Действие</th><th>Объект</th><th>Задание</th><th>Δ, с</th></tr></thead>",
      "<tbody>", rows, "</tbody></table>"
    ].join("");
  }

  function renderSummary(runs) {
    const target = $("#summary-table");
    const note = $("#summary-note");
    if (!runs.length) {
      target.innerHTML = '<p class="panel__foot">Нет выполненных заданий.</p>';
      note.textContent = "нет данных";
      return;
    }
    const byTask = {};
    runs.forEach((run) => {
      (byTask[run.task] = byTask[run.task] || []).push(run);
    });
    const users = Array.from(new Set(runs.map((run) => run.actor))).sort();
    const shortName = (id) => "Ип" + String(users.indexOf(id) + 1);
    const head = ["<tr><th>Время выполнения, с</th>", ...users.map((id) => "<th>" + shortName(id) + "<br><small>" + esc(id) + "</small></th>"), "<th>Среднее</th></tr>"].join("");
    const body = Object.keys(byTask).sort().map((task) => {
      const scenario = SCENARIOS.find((item) => item.id === task);
      const cellRuns = byTask[task];
      const map = {};
      cellRuns.forEach((run) => { map[run.actor] = (map[run.actor] || []).concat(run); });
      const cells = users.map((id) => {
        const list = map[id] || [];
        if (!list.length) return '<td class="muted-cell">—</td>';
        const mean = list.reduce((sum, run) => sum + run.total, 0) / list.length;
        return '<td class="num">' + fmt(mean) + "</td>";
      });
      const totalMean = cellRuns.reduce((sum, run) => sum + run.total, 0) / cellRuns.length;
      const goms = scenario ? scenario.steps.reduce((sum, step) => sum + step.goms, 0) : 0;
      return [
        "<tr>",
        "<td>" + esc(scenario ? scenario.title : task) + "</td>",
        cells.join(""),
        '<td class="num"><strong>' + fmt(totalMean) + "</strong></td>",
        '<td class="num muted-cell">GOMS ' + fmt(goms) + "</td>",
        "</tr>"
      ].join("");
    }).join("");
    target.innerHTML = ['<table class="table">', "<thead>", head, "</thead>", "<tbody>", body, "</tbody></table>"].join("");
    note.textContent = runs.length + " заданий · " + users.length + " испытуемых";
  }

  function renderSteps(runs) {
    const tabs = $("#steps-tabs");
    const target = $("#steps-table");
    const note = $("#steps-note");
    if (!runs.length) {
      tabs.innerHTML = "";
      target.innerHTML = '<p class="panel__foot">Нет выполненных заданий.</p>';
      note.textContent = "нет данных";
      return;
    }
    tabs.innerHTML = SCENARIOS.map((scenario, index) =>
      '<button type="button" data-steps-tab="' + scenario.id + '"' + (index === 0 ? ' class="is-active"' : "") + ">" + scenario.id + "</button>"
    ).join("");
    function drawTab(id) {
      const scenario = SCENARIOS.find((item) => item.id === id);
      const scoped = runs.filter((run) => run.task === id);
      if (!scenario || !scoped.length) {
        target.innerHTML = '<p class="panel__foot">Задания сценария ' + esc(id) + " не выполнялись.</p>";
        return;
      }
      const rows = scenario.steps.map((step) => {
        const facts = scoped.map((run) => stepTimes(run, scenario).find((item) => item.n === step.n)).map((item) => item ? item.fact : null).filter((value) => value !== null);
        const mean = facts.length ? facts.reduce((sum, value) => sum + value, 0) / facts.length : null;
        const dev = mean === null ? null : mean - step.goms;
        const devClass = dev === null ? "" : dev > 0.05 ? "dev-up" : dev < -0.05 ? "dev-down" : "";
        return [
          "<tr>",
          "<td>" + step.n + "</td>",
          "<td>" + esc(step.name) + "</td>",
          '<td class="num">' + fmt(step.goms) + "</td>",
          '<td class="num">' + fmt(mean) + "</td>",
          '<td class="num ' + devClass + '">' + (dev === null ? "—" : (dev >= 0 ? "+" : "") + fmt(dev)) + "</td>",
          '<td class="num muted-cell">' + facts.length + "/" + scoped.length + "</td>",
          "</tr>"
        ].join("");
      }).join("");
      const gomsTotal = scenario.steps.reduce((sum, step) => sum + step.goms, 0);
      const factTotals = scoped.map((run) => run.total);
      const factMean = factTotals.reduce((sum, value) => sum + value, 0) / factTotals.length;
      target.innerHTML = [
        '<table class="table">',
        "<thead><tr><th>№</th><th>Шаг сценария</th><th>GOMS, с</th><th>Факт (среднее), с</th><th>Отклонение, с</th><th>Замеров</th></tr></thead>",
        "<tbody>", rows, "</tbody>",
        "<tfoot><tr><td></td><td>Итого по сценарию</td><td class=\"num\">" + fmt(gomsTotal) + '</td><td class="num">' + fmt(factMean) + '</td><td class="num">' + (factMean >= gomsTotal ? "+" : "") + fmt(factMean - gomsTotal) + '</td><td class="num">' + scoped.length + "</td></tr></tfoot>",
        "</table>"
      ].join("");
      note.textContent = scenario.title.split("·")[1].trim() + " · " + scoped.length + " заданий";
    }
    tabs.addEventListener("click", (event) => {
      const button = event.target.closest("[data-steps-tab]");
      if (!button) return;
      $$("[data-steps-tab]", tabs).forEach((item) => item.classList.toggle("is-active", item === button));
      drawTab(button.getAttribute("data-steps-tab"));
    });
    drawTab(SCENARIOS[0].id);
  }

  /* ---------- экспорт сводных таблиц ---------- */
  function exportCSV() {
    const runs = extractRuns();
    if (!runs.length) return;
    const users = Array.from(new Set(runs.map((run) => run.actor))).sort();
    const lines = ["scenario;actor_id;duration_s;goms_s;deviation_s"];
    runs.forEach((run) => {
      const scenario = SCENARIOS.find((item) => item.id === run.task);
      const goms = scenario ? scenario.steps.reduce((sum, step) => sum + step.goms, 0) : 0;
      lines.push([run.task, run.actor, run.total.toFixed(2).replace(".", ","), goms.toFixed(2).replace(".", ","), (run.total - goms).toFixed(2).replace(".", ",")].join(";"));
    });
    const summaryBlob = new Blob(["\ufeff" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(summaryBlob);
    link.download = "petcare_summary.csv";
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(link.href);
  }

  $("#reload-btn").addEventListener("click", () => {
    events = fromStorage();
    render();
  });
  $("#log-file").addEventListener("change", (event) => {
    loadFiles(event.target.files);
  });
  $("#export-btn").addEventListener("click", exportCSV);

  events = fromStorage();
  render();
})();
