/* PetCare — прототипы экранов ролей.
   Вариант компоновки задаётся параметром ?v=1|2|3.
   Параметр ?shot=1 скрывает служебный переключатель для скриншотов. */

(function () {
  "use strict";

  var params = new URLSearchParams(window.location.search);
  var variant = params.get("v") || document.body.getAttribute("data-variant") || "1";

  if (params.get("shot") === "1") {
    document.body.classList.add("is-shot");
  }

  // Сетка видна по умолчанию. ?grid=0 выключает её, ?shot=1 скрывает
  // автоматически (если не запрошено ?grid=1), G переключает вручную.
  var gridOff = params.get("grid") === "0" ||
    (params.get("shot") === "1" && params.get("grid") !== "1");
  if (gridOff) {
    document.body.classList.add("hide-grid");
  }

  // Направляющие общей сетки: 12 колонок и вертикальный шаг 8 px.
  var overlay = document.createElement("div");
  overlay.className = "grid-overlay";
  overlay.setAttribute("aria-hidden", "true");
  for (var i = 1; i <= 12; i++) {
    var col = document.createElement("div");
    col.className = "col";
    overlay.appendChild(col);
  }
  document.body.appendChild(overlay);

  document.addEventListener("keydown", function (event) {
    if (event.key === "g" || event.key === "G" || event.key === "п" || event.key === "П") {
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      var tag = (event.target && event.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      document.body.classList.toggle("hide-grid");
    }
  });

  document.body.setAttribute("data-variant", variant);

  document.querySelectorAll("[data-variant-link]").forEach(function (link) {
    link.classList.toggle("is-active", link.getAttribute("data-variant-link") === variant);
  });

  document.querySelectorAll(".filter-row").forEach(function (row) {
    row.querySelectorAll(".chip--button").forEach(function (chip) {
      chip.addEventListener("click", function () {
        row.querySelectorAll(".chip--button").forEach(function (item) {
          item.classList.toggle("is-active", item === chip);
        });
      });
    });
  });
})();
