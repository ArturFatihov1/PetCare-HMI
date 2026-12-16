/* PetCare — практика 9. Логирование: js-Logger (консоль) и log4javascript (окно логов) */
(function (global) {
  "use strict";

  /* ---------- js-Logger: вывод в консоль браузера ---------- */
  // useDefaults() включает обработчик консоли; уровень по умолчанию — DEBUG,
  // поэтому debug-сообщения выводятся без дополнительной настройки.
  Logger.useDefaults();

  /* ---------- log4javascript: отдельное окно логов ---------- */
  // Настройка строго по примеру методички практики 9.
  var log = log4javascript.getLogger();
  var popUpAppender = new log4javascript.PopUpAppender();
  var popUpLayout = new log4javascript.PatternLayout("%d{HH:mm:ss} %-5p - %m%n");
  popUpAppender.setLayout(popUpLayout);
  log.addAppender(popUpAppender);

  // Уровень корневого логгера log4javascript по умолчанию DEBUG,
  // поэтому сообщения уровней debug/info/warn/error не фильтруются.

  // Уровень → пара вызовов: js-Logger (консоль) + log4javascript (окно логов).
  var writers = {
    debug: function (message) { Logger.debug(message); log.debug(message); },
    info: function (message) { Logger.info(message); log.info(message); },
    warn: function (message) { Logger.warn(message); log.warn(message); },
    error: function (message) { Logger.error(message); log.error(message); }
  };

  // Единая точка логирования событий прототипа; доступна глобально как window.logEvent.
  function logEvent(level, message) {
    var writer = writers[level] || writers.info;
    writer(message);
  }

  global.logEvent = logEvent;
})(window);
