/* PetCare — лабораторная работа №2. Главное меню: единая панель разделов и состояний */
(function () {
  "use strict";

  const page = document.body ? document.body.dataset.page : "";
  if (!page || page === "auth") return;

  const MENU = [
    {
      id: "order",
      label: "Заказ",
      hot: "З",
      items: [
        { cmd: "В2", label: "Каталог услуг", page: "owner", view: "catalog", go: "catalog" },
        { cmd: "В6", label: "Мои заказы", page: "owner", view: "orders", go: "orders" },
        { cmd: "В3", label: "Оформить заказ…", page: "owner", action: "order" },
        { cmd: "В5", label: "Оплатить заказ…", page: "owner", view: "orders", action: "pay" },
        { cmd: "В7", label: "Оставить отзыв…", page: "owner", view: "orders", action: "review" },
        { cmd: "В8", label: "Обращение в поддержку…", page: "owner", action: "owner-support" }
      ]
    },
    {
      id: "executor",
      label: "Исполнитель",
      hot: "И",
      items: [
        { cmd: "В12", label: "Лента заказов", page: "executor", view: "feed", go: "feed" },
        { cmd: "В13", label: "Принять заказ", page: "executor", view: "feed", action: "accept" },
        { cmd: "В14", label: "Завершить заказ", page: "executor", view: "feed", action: "complete" },
        { cmd: "В9", label: "Верификация…", page: "executor", action: "verify" },
        { cmd: "В10", label: "Мои услуги", page: "executor", view: "services", go: "services" },
        { cmd: "В10", label: "Добавить услугу…", page: "executor", view: "services", action: "add-service" },
        { cmd: "В11", label: "Изменить услугу…", page: "executor", view: "services", action: "edit-service" },
        { cmd: "В15", label: "Баланс и выплаты", page: "executor", view: "balance", go: "balance" },
        { cmd: "В16", label: "Вывести средства…", page: "executor", view: "balance", action: "payout" }
      ]
    },
    {
      id: "support",
      label: "Поддержка",
      hot: "П",
      items: [
        { cmd: "В18", label: "Очередь обращений", page: "support", go: "support-queue" },
        { cmd: "В21", label: "Карточка обращения", page: "support", action: "case" },
        { cmd: "В19", label: "Оформить возврат…", page: "support", action: "refund" },
        { cmd: "В20", label: "Отклонить возврат…", page: "support", action: "refuse" },
        { cmd: "В22", label: "Решение по спору…", page: "support", action: "dispute" }
      ]
    },
    {
      id: "admin",
      label: "Администрирование",
      hot: "А",
      items: [
        { cmd: "В23", label: "Справочники", page: "admin", view: "refs", go: "refs" },
        { cmd: "В23", label: "Добавить запись…", page: "admin", view: "refs", action: "add-record" },
        { cmd: "В24", label: "Пользователи", page: "admin", view: "users", go: "users" },
        { cmd: "В25", label: "Блокировать пользователя…", page: "admin", view: "users", action: "block" },
        { cmd: "В26", label: "Верификация", page: "admin", view: "verification", go: "verification" },
        { cmd: "В27", label: "Подтвердить заявку", page: "admin", view: "verification", action: "approve" },
        { cmd: "В27", label: "Отклонить заявку…", page: "admin", view: "verification", action: "reject" },
        { cmd: "Б5", label: "Журнал действий", page: "admin", view: "log", go: "log" }
      ]
    },
    {
      id: "help",
      label: "Справка",
      hot: "С",
      items: [
        { label: "О сервисе", action: "about" },
        { label: "Горячие клавиши", action: "hotkeys" },
        { label: "Выход", action: "logout" }
      ]
    }
  ];

  const $ = (selector, scope = document) => scope.querySelector(selector);
  const $$ = (selector, scope = document) => Array.from(scope.querySelectorAll(selector));

  function currentView() {
    const active = $("[data-view].is-active");
    if (active) return active.dataset.view;
    const hash = window.location.hash.replace("#", "");
    return hash || "";
  }

  function modalIsOpen() {
    return $$(".modal").some((modal) => !modal.hidden);
  }

  function actionAvailable(item) {
    if (item.action === "order") return !!$("[data-order-service]");
    if (item.action === "pay") return !!$("#to-payment");
    if (item.action === "review") return !!$("[data-open-review]:not([disabled])");
    if (item.action === "owner-support") return !!$("#owner-support-form");
    if (item.action === "accept") return !!$("[data-accept-order]:not([disabled])");
    if (item.action === "complete") return !!$("#complete-order:not([disabled])");
    if (item.action === "verify") return !!$('[data-open="#verify-modal"]');
    if (item.action === "add-service") return !!$("#add-service");
    if (item.action === "edit-service") return !!$("[data-edit-service]");
    if (item.action === "payout") return !!$('[data-open="#payout-modal"]');
    if (item.action === "case") return !!$("[data-case-id].is-selected");
    if (item.action === "refund" || item.action === "refuse" || item.action === "dispute") return !!$("#case-apply");
    if (item.action === "add-record") return !!$('[data-open="#record-modal"]');
    if (item.action === "block") return !!$("#block-user-btn");
    if (item.action === "approve") return !!$("[data-verify-approve]:not([disabled])");
    if (item.action === "reject") return !!$("[data-verify-reject]:not([disabled])");
    return true;
  }

  function itemAvailable(item) {
    if (item.page && item.page !== page) return false;
    /* Разделы навигации доступны на любом экране роли; действия привязаны к экранной форме. */
    if (item.action && item.view && item.view !== currentView()) return false;
    if (modalIsOpen() && item.action !== "about" && item.action !== "hotkeys" && item.action !== "logout") return false;
    return actionAvailable(item);
  }

  const nav = document.createElement("nav");
  nav.className = "mainmenu";
  nav.setAttribute("aria-label", "Главное меню приложения");

  const inner = document.createElement("div");
  inner.className = "mainmenu__inner";

  const caption = document.createElement("span");
  caption.className = "mainmenu__caption";
  caption.textContent = "Главное меню";

  const sections = document.createElement("div");
  sections.className = "mainmenu__sections";

  MENU.forEach((section) => {
    const wrap = document.createElement("div");
    wrap.className = "mainmenu__section";
    wrap.dataset.menuSection = section.id;

    const top = document.createElement("button");
    top.type = "button";
    top.className = "mainmenu__top";
    top.setAttribute("aria-expanded", "false");
    top.setAttribute("aria-haspopup", "true");
    top.setAttribute("accesskey", section.hot.toLowerCase());
    top.title = "Alt+" + section.hot;
    top.textContent = section.label;
    top.insertAdjacentHTML("beforeend", ' <i class="icon i-chevron" aria-hidden="true"></i>');

    const panel = document.createElement("div");
    panel.className = "mainmenu__panel";
    panel.hidden = true;

    section.items.forEach((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "mainmenu__item";
      button.dataset.menuId = section.id + ":" + (item.action || item.go || item.label);
      button.innerHTML = '<span class="mainmenu__label">' + item.label + "</span>" +
        (item.cmd ? '<span class="mainmenu__cmd">' + item.cmd + "</span>" : "");

      button.addEventListener("click", () => {
        if (button.classList.contains("is-disabled")) return;
        closeAll();
        run(item);
        window.setTimeout(refresh, 40);
      });

      panel.appendChild(button);
    });

    top.addEventListener("click", (event) => {
      event.stopPropagation();
      const willOpen = panel.hidden;
      closeAll();
      panel.hidden = !willOpen;
      top.setAttribute("aria-expanded", String(willOpen));
      wrap.classList.toggle("is-open", willOpen);
    });

    wrap.append(top, panel);
    sections.appendChild(wrap);
  });

  const state = document.createElement("span");
  state.className = "mainmenu__state";
  state.setAttribute("aria-live", "polite");

  inner.append(caption, sections, state);
  nav.appendChild(inner);

  const header = $(".site-header");
  if (header && header.parentElement) header.insertAdjacentElement("afterend", nav);
  else document.body.insertBefore(nav, document.body.firstChild);

  function closeAll() {
    $$(".mainmenu__panel", nav).forEach((panel) => { panel.hidden = true; });
    $$(".mainmenu__top", nav).forEach((top) => { top.setAttribute("aria-expanded", "false"); });
    $$(".mainmenu__section", nav).forEach((wrap) => { wrap.classList.remove("is-open"); });
  }

  document.addEventListener("click", (event) => {
    if (!event.target.closest(".mainmenu")) closeAll();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeAll();
  });

  const STATE_NAMES = {
    "owner:catalog": "М2 · Каталог услуг",
    "owner:orders": "М3 · Мои заказы",
    "owner:support": "М4 · Поддержка владельца",
    "executor:feed": "М5 · Лента заказов",
    "executor:services": "М6 · Мои услуги",
    "executor:balance": "М7 · Баланс и выплаты",
    "support:": "М8 · Очередь обращений",
    "admin:refs": "М9 · Справочники",
    "admin:users": "М10 · Пользователи",
    "admin:verification": "М11 · Верификация",
    "admin:log": "М12 · Журнал действий"
  };

  function refresh() {
    const view = currentView();
    const blocked = modalIsOpen();
    let enabledCount = 0;

    $$(".mainmenu__section", nav).forEach((wrap) => {
      const id = wrap.dataset.menuSection;
      const section = MENU.find((entry) => entry.id === id);
      let sectionEnabled = 0;
      $$(".mainmenu__item", wrap).forEach((button, index) => {
        const item = section.items[index];
        const ok = itemAvailable(item);
        button.classList.toggle("is-disabled", !ok);
        button.setAttribute("aria-disabled", String(!ok));
        button.tabIndex = ok ? 0 : -1;
        if (ok) sectionEnabled += 1;
      });
      wrap.querySelector(".mainmenu__top").classList.toggle("is-dim", sectionEnabled === 0);
      enabledCount += sectionEnabled;
    });

    if (blocked) state.textContent = "Открыто модальное окно · команды меню недоступны";
    else state.textContent = STATE_NAMES[page + ":" + view] || "Демо-режим";
    state.dataset.enabled = String(enabledCount);
  }

  function clickFirst(selector) {
    const node = $(selector);
    if (node && !node.disabled) node.click();
    return !!node;
  }

  function chooseDecision(value) {
    const radio = $('input[name="decision"][value="' + value + '"]');
    if (!radio) return;
    radio.checked = true;
    radio.dispatchEvent(new Event("change", { bubbles: true }));
  }

  function run(item) {
    if (item.go) {
      if (item.go === "support-queue") {
        const queue = $("#queue-title");
        if (queue) queue.scrollIntoView({ block: "start", behavior: "smooth" });
        return;
      }
      if (item.go === "catalog" || item.go === "orders" || item.go === "support" ||
          item.go === "feed" || item.go === "services" || item.go === "balance" ||
          item.go === "refs" || item.go === "users" || item.go === "verification" ||
          item.go === "log") {
        window.location.hash = item.go;
        return;
      }
    }

    switch (item.action) {
      case "order":
        clickFirst("[data-order-service]");
        break;
      case "pay":
        clickFirst("[data-order-service]");
        window.setTimeout(() => clickFirst("#to-payment"), 60);
        break;
      case "review":
        clickFirst("[data-open-review]");
        break;
      case "owner-support":
        window.location.hash = "support";
        window.setTimeout(() => {
          const form = $("#owner-support-form");
          if (form) {
            form.scrollIntoView({ block: "center", behavior: "smooth" });
            const field = form.querySelector("input, textarea, select");
            if (field) field.focus({ preventScroll: true });
          }
        }, 60);
        break;
      case "accept":
        clickFirst("[data-accept-order]:not([disabled])");
        break;
      case "complete":
        clickFirst("#complete-order");
        break;
      case "verify":
        if (window.petcareOpenModal) window.petcareOpenModal("#verify-modal");
        else clickFirst('[data-open="#verify-modal"]');
        break;
      case "add-service":
        clickFirst("#add-service");
        break;
      case "edit-service":
        clickFirst("[data-edit-service]");
        break;
      case "payout":
        clickFirst('[data-open="#payout-modal"]');
        break;
      case "case":
        const selected = $("[data-case-id].is-selected");
        if (selected) selected.scrollIntoView({ block: "center", behavior: "smooth" });
        const reply = $("#case-reply");
        if (reply) reply.focus({ preventScroll: true });
        break;
      case "refund":
        chooseDecision("full");
        clickFirst("#case-apply");
        break;
      case "refuse":
        chooseDecision("refuse");
        clickFirst("#case-apply");
        break;
      case "dispute":
        chooseDecision("partial");
        clickFirst("#case-apply");
        break;
      case "add-record":
        clickFirst('[data-open="#record-modal"]');
        break;
      case "block":
        clickFirst("#block-user-btn");
        break;
      case "approve":
        clickFirst("[data-verify-approve]:not([disabled])");
        break;
      case "reject":
        clickFirst("[data-verify-reject]:not([disabled])");
        break;
      case "about":
        if (window.petcareStatus) window.petcareStatus("PetCare — учебный сервис онлайн-заказа услуг по уходу за домашними животными. Демо-прототип, данные не отправляются на сервер.", "info");
        break;
      case "hotkeys":
        showHotkeys();
        break;
      case "logout":
        clickFirst("[data-logout]");
        break;
      default:
        break;
    }
  }

  function showHotkeys() {
    let modal = $("#menu-hotkeys");
    if (!modal) {
      modal = document.createElement("div");
      modal.className = "modal";
      modal.id = "menu-hotkeys";
      modal.hidden = true;
      modal.innerHTML =
        '<div class="modal__backdrop" data-close></div>' +
        '<div class="modal__panel tint-blue" role="dialog" aria-modal="true" aria-labelledby="menu-hotkeys-title">' +
          '<div class="modal__head"><div><h2 id="menu-hotkeys-title">Горячие клавиши</h2><p>Главное меню · лабораторная работа №2</p></div>' +
          '<button class="modal__close" type="button" data-close aria-label="Закрыть"><i class="icon i-x" aria-hidden="true"></i></button></div>' +
          '<div class="modal__body"><div class="hotkey-grid">' +
            '<span><kbd>Alt</kbd> + <kbd>З</kbd></span><span>раздел «Заказ»</span>' +
            '<span><kbd>Alt</kbd> + <kbd>И</kbd></span><span>раздел «Исполнитель»</span>' +
            '<span><kbd>Alt</kbd> + <kbd>П</kbd></span><span>раздел «Поддержка»</span>' +
            '<span><kbd>Alt</kbd> + <kbd>А</kbd></span><span>раздел «Администрирование»</span>' +
            '<span><kbd>Alt</kbd> + <kbd>С</kbd></span><span>раздел «Справка»</span>' +
            '<span><kbd>Esc</kbd></span><span>закрыть меню или окно</span>' +
          '</div></div>' +
        '</div>';
      document.body.appendChild(modal);
      modal.addEventListener("click", (event) => {
        if (event.target.closest("[data-close]") || event.target.classList.contains("modal__backdrop")) {
          modal.hidden = true;
          document.body.classList.remove("modal-open");
          refresh();
        }
      });
    }
    modal.hidden = false;
    document.body.classList.add("modal-open");
    refresh();
  }

  window.addEventListener("hashchange", () => window.setTimeout(refresh, 0));
  document.addEventListener("click", () => window.setTimeout(refresh, 0));
  const observer = new MutationObserver(() => refresh());
  observer.observe(document.body, { attributes: true, attributeFilter: ["class"] });
  window.petcareRefreshMenu = refresh;
  refresh();
})();
