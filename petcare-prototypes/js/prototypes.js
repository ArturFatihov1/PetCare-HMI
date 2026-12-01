/* PetCare — лабораторная работа №1.
   Общие сценарии демонстрационных прототипов:
   переключение макетной сетки, вкладок входа и выбор демо-аккаунта. */

(function () {
  "use strict";

  var params = new URLSearchParams(window.location.search);
  var overlay = document.getElementById("gridOverlay");

  // Сетка видна по умолчанию. ?grid=0 выключает её, ?shot=1 скрывает
  // автоматически (если не запрошено ?grid=1), G переключает вручную.
  var gridOff = params.get("grid") === "0" ||
    (params.get("shot") === "1" && params.get("grid") !== "1");
  if (gridOff) {
    document.body.classList.add("hide-grid");
  }

  document.addEventListener("keydown", function (event) {
    if (event.key === "g" || event.key === "G" || event.key === "п" || event.key === "П") {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      var tag = (event.target && event.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      document.body.classList.toggle("hide-grid");
    }
  });

  if (params.get("shot") === "1") {
    document.body.classList.add("is-shot");
    document.documentElement.style.scrollBehavior = "auto";

    // Для съёмки отдельных секций: ?shot=1&section=services
    var section = params.get("section");
    if (section) {
      var target = document.getElementById(section);
      if (target) {
        var siblings = Array.prototype.slice.call(target.parentElement.children);
        siblings.slice(0, siblings.indexOf(target)).forEach(function (node) {
          node.style.display = "none";
        });
        window.scrollTo(0, 0);
      }
    }
  }

  var tabs = document.querySelectorAll("[data-tab]");
  var panels = document.querySelectorAll("[data-panel]");

  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      var name = tab.getAttribute("data-tab");
      tabs.forEach(function (item) {
        var active = item === tab;
        item.classList.toggle("is-active", active);
        item.setAttribute("aria-selected", active ? "true" : "false");
      });
      panels.forEach(function (panel) {
        panel.hidden = panel.getAttribute("data-panel") !== name;
      });
    });
  });

  var codeInput = document.querySelector(".code-input");
  var demoCards = document.querySelectorAll("[data-code]");
  var note = document.querySelector(".form-note");

  demoCards.forEach(function (card) {
    card.addEventListener("click", function () {
      demoCards.forEach(function (item) {
        item.classList.toggle("is-picked", item === card);
      });
      if (codeInput) {
        codeInput.value = card.getAttribute("data-code");
        codeInput.focus();
      }
      if (note) {
        note.textContent = "Выбран демо-аккаунт: " + card.getAttribute("data-role") + ". Нажмите «Войти».";
        note.classList.remove("is-ok");
      }
    });
  });

  var loginForm = document.querySelector("[data-login-form]");
  if (loginForm) {
    loginForm.addEventListener("submit", function (event) {
      event.preventDefault();
      var code = codeInput ? codeInput.value.trim() : "";
      var roles = { "1": "владелец питомца", "2": "исполнитель", "3": "техподдержка", "4": "администратор" };
      if (note) {
        if (roles[code]) {
          note.textContent = "Демо-режим: код " + code + " — " + roles[code] + ". В полном прототипе откроется экран роли.";
          note.classList.add("is-ok");
        } else {
          note.textContent = "Такого кода нет. Введите одну цифру от 1 до 4.";
          note.classList.remove("is-ok");
        }
      }
    });
  }

  var registerForm = document.querySelector("[data-register-form]");
  if (registerForm) {
    registerForm.addEventListener("submit", function (event) {
      event.preventDefault();
      if (note) {
        note.textContent = "Демо-режим: заявка на регистрацию не отправляется на сервер.";
        note.classList.add("is-ok");
      }
    });
  }
})();
