/* PetCare — практика 7. Ядро: демо-вход, модальные окна, навигация, статусная строка */
(function () {
  "use strict";

  logEvent("debug", "Загружена страница " + (window.location.pathname.split("/").pop() || "index.html") + " (раздел: " + (document.body ? document.body.dataset.page || "auth" : "auth") + ").");

  const $ = (sel, scope = document) => scope.querySelector(sel);
  const $$ = (sel, scope = document) => Array.from(scope.querySelectorAll(sel));
  const money = (n) => `${Number(n).toLocaleString("ru-RU")} \u20BD`;

  const accounts = {
    "1": { code: "1", name: "Анна Ф.", initials: "АФ", role: "Владелец питомца", page: "owner.html", note: "Чипси · хаски" },
    "2": { code: "2", name: "Марат С.", initials: "МС", role: "Исполнитель", page: "executor.html", note: "выгул и груминг" },
    "3": { code: "3", name: "Служба поддержки", initials: "ТП", role: "Техподдержка", page: "support.html", note: "очередь обращений" },
    "4": { code: "4", name: "Дина А.", initials: "ДА", role: "Администратор", page: "admin.html", note: "полный доступ" }
  };

  function saveSession(user) {
    try {
      sessionStorage.setItem("petcare_user", JSON.stringify(user));
    } catch (error) {
      /* file:// в некоторых браузерах запрещает storage — демо продолжает работать */
    }
  }

  function goToAccount(code) {
    const account = accounts[String(code).trim()];
    if (!account) return false;
    saveSession(account);
    window.location.href = account.page;
    return true;
  }

  /* ---------- Статусная строка (Б6.5) ---------- */
  function setStatus(message, state = "success") {
    const bar = $("#statusbar");
    if (!bar) return;
    const text = $("#status-message", bar);
    if (text) text.textContent = message;
    bar.hidden = false;
    bar.dataset.state = state;
    bar.dataset.lastMessage = message;
  }
  window.petcareStatus = setStatus;

  const retry = $("[data-status-retry]");
  if (retry) {
    retry.addEventListener("click", () => setStatus("Повторная попытка выполнена. Все сервисы доступны.", "success"));
  }
  const statusClose = $("[data-status-close]");
  if (statusClose) {
    statusClose.addEventListener("click", () => {
      const bar = $("#statusbar");
      if (bar) bar.hidden = true;
    });
  }

  /* ---------- Модальные окна ---------- */
  function visibleModals() {
    return $$(".modal").filter((modal) => !modal.hidden);
  }

  function openModal(target) {
    const modal = typeof target === "string" ? $(target) : target;
    if (!modal) return;
    logEvent("debug", "Открыто модальное окно: " + (modal.id || "без названия") + ".");
    visibleModals().forEach((item) => { item.hidden = true; });
    modal.hidden = false;
    document.body.classList.add("modal-open");
    const focusable = modal.querySelector("[autofocus]")
      || modal.querySelector("input:not([type=hidden]), select, textarea")
      || modal.querySelector("button");
    if (focusable) window.setTimeout(() => focusable.focus(), 0);
  }

  function closeModal(modal) {
    if (!modal) return;
    modal.hidden = true;
    if (!visibleModals().length) document.body.classList.remove("modal-open");
  }
  window.petcareOpenModal = openModal;
  window.petcareCloseModal = closeModal;

  document.addEventListener("click", (event) => {
    const opener = event.target.closest("[data-open]");
    if (opener) {
      event.preventDefault();
      openModal(opener.getAttribute("data-open"));
      return;
    }
    const closer = event.target.closest("[data-close]");
    if (closer) {
      event.preventDefault();
      closeModal(closer.closest(".modal"));
      return;
    }
    if (event.target.classList.contains("modal__backdrop")) {
      closeModal(event.target.closest(".modal"));
    }
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      const modals = visibleModals();
      if (modals.length) closeModal(modals[modals.length - 1]);
      $$(".dropdown__panel").forEach((panel) => { panel.hidden = true; });
    }
  });

  /* ---------- Выпадающие панели ---------- */
  $$("[data-dropdown-trigger]").forEach((trigger) => {
    trigger.addEventListener("click", (event) => {
      event.stopPropagation();
      const panel = trigger.parentElement.querySelector(".dropdown__panel");
      if (!panel) return;
      const willOpen = panel.hidden;
      $$(".dropdown__panel").forEach((item) => { item.hidden = true; });
      panel.hidden = !willOpen;
    });
  });
  document.addEventListener("click", (event) => {
    if (!event.target.closest("[data-dropdown]")) {
      $$(".dropdown__panel").forEach((panel) => { panel.hidden = true; });
    }
  });

  /* ---------- Переключение экранов по hash ---------- */
  const views = $$("[data-view]");
  function showView(name) {
    if (!views.length) return;
    const selected = views.find((view) => view.dataset.view === name) || views[0];
    logEvent("debug", "Открыт раздел: " + selected.dataset.view + ".");
    views.forEach((view) => view.classList.toggle("is-active", view === selected));
    $$("[data-view-link]").forEach((link) => {
      const active = link.dataset.viewLink === selected.dataset.view;
      link.classList.toggle("is-active", active);
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    });
  }
  function viewFromHash() {
    showView(window.location.hash.replace("#", ""));
  }
  if (views.length) {
    window.addEventListener("hashchange", viewFromHash);
    viewFromHash();
  }

  /* ---------- Вкладки ---------- */
  $$("[data-tabs]").forEach((tabs) => {
    tabs.addEventListener("click", (event) => {
      const button = event.target.closest("[data-tab]");
      if (!button) return;
      logEvent("debug", "Открыта вкладка: " + button.dataset.tab + ".");
      const scope = tabs.closest("[data-tab-scope]") || document;
      $$("[data-tab]", tabs).forEach((item) => item.classList.toggle("is-active", item === button));
      $$("[data-tab-panel]", scope).forEach((panel) => {
        panel.hidden = panel.dataset.tabPanel !== button.dataset.tab;
      });
    });
  });

  /* ---------- Демо-действия ---------- */
  document.addEventListener("click", (event) => {
    const action = event.target.closest("[data-demo-action]");
    if (!action) return;
    event.preventDefault();
    setStatus(action.dataset.demoAction, action.dataset.demoState || "success");
    const modal = action.closest(".modal");
    if (modal && action.dataset.keepOpen !== "true") closeModal(modal);
  });

  /* ---------- Выход ---------- */
  $$("[data-logout]").forEach((link) => {
    link.addEventListener("click", (event) => {
      event.preventDefault();
      try { sessionStorage.removeItem("petcare_user"); } catch (error) { /* no-op */ }
      logEvent("info", "Выход из аккаунта.");
      window.location.href = "index.html";
    });
  });

  /* ---------- Имена выбранных файлов ---------- */
  $$("[data-file-input]").forEach((input) => {
    input.addEventListener("change", () => {
      const label = input.closest("label") || input.parentElement;
      const target = label ? label.querySelector("[data-file-name]") : null;
      if (!target) return;
      target.textContent = input.files && input.files[0] ? input.files[0].name : target.dataset.emptyText || "Файл не выбран";
    });
  });

  /* ---------- Вход по коду 1–4 ---------- */
  const loginForm = $("#login-form");
  if (loginForm) {
    const codeInput = $("#access-code");
    const error = $("#login-error");

    if (codeInput) {
      codeInput.addEventListener("input", () => {
        codeInput.value = codeInput.value.replace(/\D/g, "").slice(0, 1);
        codeInput.classList.remove("input--error");
        if (error) error.hidden = true;
      });
    }

    loginForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const code = codeInput ? codeInput.value.trim() : "";
      if (!accounts[code]) {
        if (error) error.hidden = false;
        if (codeInput) {
          codeInput.classList.add("input--error");
          codeInput.focus();
        }
        setStatus("Неверный код доступа. Введите 1, 2, 3 или 4.", "error");
        logEvent("warn", "Неверный код доступа: «" + code + "» (допустимы коды 1–4).");
        return;
      }
      logEvent("info", "Вход по коду: " + code + " — " + accounts[code].role + ".");
      setStatus(`Вход выполнен: ${accounts[code].role}.`, "success");
      goToAccount(code);
    });

    $$("[data-login-code]").forEach((button) => {
      button.addEventListener("click", () => {
        const code = button.dataset.loginCode;
        if (codeInput) codeInput.value = code;
        logEvent("info", "Быстрый вход по коду: " + code + (accounts[code] ? " — " + accounts[code].role : "") + ".");
        goToAccount(code);
      });
    });
  }

  /* ---------- Вкладки авторизации ---------- */
  const authTabs = $("#auth-tabs");
  if (authTabs) {
    const panels = $$("[data-auth-panel]");
    function showAuthPanel(name) {
      panels.forEach((panel) => { panel.hidden = panel.dataset.authPanel !== name; });
      $$("[data-auth-tab]", authTabs).forEach((button) => {
        button.classList.toggle("is-active", button.dataset.authTab === name);
      });
      authTabs.hidden = name === "confirm";
      logEvent("debug", "Открыта вкладка авторизации: " + name + ".");
    }
    $$("[data-auth-tab]", authTabs).forEach((button) => {
      button.addEventListener("click", () => showAuthPanel(button.dataset.authTab));
    });
    window.petcareShowAuthPanel = showAuthPanel;
  }

  /* ---------- Регистрация и подтверждение email ---------- */
  const registerForm = $("#register-form");
  if (registerForm) {
    const rolePages = { owner: "owner.html", executor: "executor.html", support: "support.html", admin: "admin.html" };
    const roleNames = { owner: "Владелец питомца", executor: "Исполнитель", support: "Техподдержка", admin: "Администратор" };
    let pending = null;

    registerForm.addEventListener("invalid", (event) => {
      const field = event.target;
      const rule = field.validity && field.validity.valueMissing ? "обязательное поле не заполнено" : "значение не прошло проверку";
      logEvent("warn", "Регистрация: поле «" + (field.name || field.id || field.type || "без имени") + "» — " + rule + ".");
    }, true);

    registerForm.addEventListener("submit", (event) => {
      event.preventDefault();
      if (!registerForm.reportValidity()) return;
      const role = $("#reg-role").value;
      const email = $("#reg-email").value.trim();
      const name = $("#reg-name").value.trim() || "Новый пользователь";
      logEvent("info", "Регистрация: роль «" + roleNames[role] + "», email " + email + ".");
      pending = { role, email, name };
      const emailTarget = $("#confirm-email");
      if (emailTarget) emailTarget.textContent = email;
      if (window.petcareShowAuthPanel) window.petcareShowAuthPanel("confirm");
      const boxes = $$(".code-boxes input");
      if (boxes[0]) boxes[0].focus();
      setStatus("Код подтверждения отправлен на " + email + " (демо: введите любые 4 цифры).", "info");
    });

    const boxes = $$(".code-boxes input");
    boxes.forEach((box, index) => {
      box.addEventListener("input", () => {
        box.value = box.value.replace(/\D/g, "").slice(0, 1);
        if (box.value && boxes[index + 1]) boxes[index + 1].focus();
      });
      box.addEventListener("keydown", (event) => {
        if (event.key === "Backspace" && !box.value && boxes[index - 1]) boxes[index - 1].focus();
      });
    });

    const confirmForm = $("#confirm-form");
    if (confirmForm) {
      confirmForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const code = boxes.map((box) => box.value).join("");
        const error = $("#confirm-error");
        if (code.length !== 4) {
          if (error) error.hidden = false;
          setStatus("Введите все четыре цифры кода подтверждения.", "error");
          logEvent("warn", "Подтверждение email: введено " + code.length + " из 4 цифр кода.");
          return;
        }
        if (!pending) return;
        saveSession({ code: "new", name: pending.name, role: roleNames[pending.role], page: rolePages[pending.role], email: pending.email });
        logEvent("info", "Email подтверждён: " + pending.email + " (роль «" + roleNames[pending.role] + "»).");
        setStatus("Email подтверждён. Открываем экран роли.", "success");
        window.location.href = rolePages[pending.role];
      });
    }

    const changeEmail = $("#change-email");
    if (changeEmail) {
      changeEmail.addEventListener("click", () => {
        if (window.petcareShowAuthPanel) window.petcareShowAuthPanel("register");
        const email = $("#reg-email");
        if (email) email.focus();
      });
    }

    const resend = $("#resend-code");
    if (resend) {
      resend.addEventListener("click", () => {
        const note = $("#resend-note");
        if (note) note.textContent = "Код отправлен повторно (демо)";
        setStatus("Код подтверждения отправлен повторно.", "success");
      });
    }
  }

  const forgot = $("#forgot-password");
  if (forgot) {
    forgot.addEventListener("click", (event) => {
      event.preventDefault();
      setStatus("Демо-режим: восстановление пароля недоступно. Используйте код 1–4.", "info");
    });
  }

  /* ---------- Формы профиля ---------- */
  $$("[data-profile-form]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      const modal = form.closest(".modal");
      if (modal) closeModal(modal);
      setStatus("Изменения профиля сохранены (демо).", "success");
    });
  });
})();
