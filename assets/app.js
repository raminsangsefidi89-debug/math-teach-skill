/**
 * منطق مشترک سایت آموزش ریاضی فارسی
 * - حالت راحتی (روشن/تاریک، اندازه متن، کاهش حرکت، حالت تمرکز) با ذخیره در localStorage
 * - رندر فرمول‌های چپ‌به‌راست با KaTeX
 * - مدیریت ماژول‌های درس (فهرست خودکار، مثال گام‌به‌گام تعاملی، تمرین و بازخورد)
 * - فهرست و جست‌وجوی زنده فارسی در index.html
 * - بارگذاری مشروط JSXGraph فقط در صفحه‌های دارای نمودار
 */
(function () {
  "use strict";

  var STORAGE_KEY = "math-teach-settings-v1";

  var DEFAULT_SETTINGS = {
    theme: "light",
    fontSize: "md",
    reduceMotion: false,
    focusMode: false
  };

  var VALID_FONT_SIZES = { sm: true, md: true, lg: true, xl: true };

  var MODULE_LABELS = {
    explain: "توضیح",
    steps: "مثال گام‌به‌گام",
    graph: "نمودار",
    practice: "تمرین",
    tip: "نکته"
  };

  /* ------------------------------------------------------------------------
     ابزارهای کمکی فارسی
     ------------------------------------------------------------------------ */

  function toFaDigits(value) {
    var str = String(value);
    var fa = "۰۱۲۳۴۵۶۷۸۹";
    return str.replace(/[0-9]/g, function (d) {
      return fa[Number(d)];
    });
  }

  function normalizePersian(text) {
    if (!text) return "";
    return String(text)
      .replace(/\u064A/g, "\u06CC") /* ي -> ی */
      .replace(/\u0643/g, "\u06A9") /* ك -> ک */
      .replace(/[\u064B-\u065F\u0670]/g, "") /* اعراب */
      .replace(/[\u200C\u200D\u200E\u200F\u0640]/g, " ")
      .replace(/[۰-۹]/g, function (d) {
        return String("۰۱۲۳۴۵۶۷۸۹".indexOf(d));
      })
      .replace(/[٠-٩]/g, function (d) {
        return String("٠١٢٣٤٥٦٧٨٩".indexOf(d));
      })
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatNum(n) {
    if (!Number.isFinite(n)) return "—";
    var rounded = Math.round(n * 100) / 100;
    if (Math.abs(rounded) < 1e-9) rounded = 0;
    return String(rounded);
  }

  function readSavedSettings() {
    var defaults = Object.assign({}, DEFAULT_SETTINGS);
    try {
      if (
        window.matchMedia &&
        window.matchMedia("(prefers-color-scheme: dark)").matches
      ) {
        defaults.theme = "dark";
      }
      if (
        window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches
      ) {
        defaults.reduceMotion = true;
      }
    } catch (_) {
      /* نادیده گرفتن در محیط‌های بدون matchMedia */
    }

    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return defaults;
      var parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object") return defaults;

      return {
        theme: parsed.theme === "dark" || parsed.theme === "light" ? parsed.theme : defaults.theme,
        fontSize: VALID_FONT_SIZES[parsed.fontSize] ? parsed.fontSize : defaults.fontSize,
        reduceMotion: typeof parsed.reduceMotion === "boolean" ? parsed.reduceMotion : defaults.reduceMotion,
        focusMode: typeof parsed.focusMode === "boolean" ? parsed.focusMode : false
      };
    } catch (_) {
      return defaults;
    }
  }

  function writeSavedSettings(settings) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    } catch (_) {
      /* ذخیره‌سازی در دسترس نیست؛ بدون خطا ادامه بده */
    }
  }

  /* ------------------------------------------------------------------------
     ۱. حالت راحتی (روشن/تاریک، اندازه متن، کاهش حرکت، حالت تمرکز)
     ------------------------------------------------------------------------ */

  var currentSettings = readSavedSettings();
  var comfortStatusTimer = null;
  var dialogOpener = null;

  function applySettings(next, shouldSave) {
    currentSettings = {
      theme: next.theme === "dark" ? "dark" : "light",
      fontSize: VALID_FONT_SIZES[next.fontSize] ? next.fontSize : "md",
      reduceMotion: Boolean(next.reduceMotion),
      focusMode: Boolean(next.focusMode)
    };

    var root = document.documentElement;
    var prevTheme = root.getAttribute("data-theme");

    root.setAttribute("data-theme", currentSettings.theme);
    root.setAttribute("data-font-size", currentSettings.fontSize);
    root.setAttribute("data-reduce-motion", currentSettings.reduceMotion ? "true" : "false");
    root.setAttribute("data-focus-mode", currentSettings.focusMode ? "true" : "false");

    syncComfortControls();

    if (shouldSave) {
      writeSavedSettings(currentSettings);
      showSavedNotice();
    }

    if (prevTheme !== currentSettings.theme) {
      window.dispatchEvent(
        new CustomEvent("math:themechange", {
          detail: { theme: currentSettings.theme }
        })
      );
    }
  }

  function showSavedNotice() {
    var statusEl = document.getElementById("comfort-save-status");
    if (!statusEl) return;
    statusEl.textContent = "ذخیره شد";
    if (comfortStatusTimer) window.clearTimeout(comfortStatusTimer);
    comfortStatusTimer = window.setTimeout(function () {
      statusEl.textContent = "";
    }, 2200);
  }

  function syncComfortControls() {
    var isDark = currentSettings.theme === "dark";

    /* دکمه سریع تغییر تم در سربرگ */
    var themeButtons = document.querySelectorAll("[data-theme-quick-toggle]");
    for (var i = 0; i < themeButtons.length; i++) {
      var btn = themeButtons[i];
      btn.setAttribute("aria-pressed", isDark ? "true" : "false");
      btn.setAttribute(
        "aria-label",
        isDark ? "تغییر به حالت روشن" : "تغییر به حالت تاریک"
      );
      btn.setAttribute("title", isDark ? "حالت روشن" : "حالت تاریک");
      var sunIcon = btn.querySelector("[data-icon-sun]");
      var moonIcon = btn.querySelector("[data-icon-moon]");
      if (sunIcon) sunIcon.hidden = !isDark;
      if (moonIcon) moonIcon.hidden = isDark;
    }

    /* دکمه‌های انتخاب تم در پنجره حالت راحتی */
    var themeOptions = document.querySelectorAll("[data-setting-theme]");
    for (var t = 0; t < themeOptions.length; t++) {
      var optTheme = themeOptions[t];
      optTheme.setAttribute(
        "aria-pressed",
        optTheme.getAttribute("data-setting-theme") === currentSettings.theme ? "true" : "false"
      );
    }

    /* دکمه‌های اندازه متن */
    var fontOptions = document.querySelectorAll("[data-setting-font]");
    for (var f = 0; f < fontOptions.length; f++) {
      var optFont = fontOptions[f];
      optFont.setAttribute(
        "aria-pressed",
        optFont.getAttribute("data-setting-font") === currentSettings.fontSize ? "true" : "false"
      );
    }

    /* کلیدهای کاهش حرکت و حالت تمرکز */
    var motionSwitch = document.getElementById("setting-reduce-motion");
    if (motionSwitch) motionSwitch.checked = currentSettings.reduceMotion;

    var focusSwitch = document.getElementById("setting-focus-mode");
    if (focusSwitch) focusSwitch.checked = currentSettings.focusMode;

    var focusToggleBtns = document.querySelectorAll("[data-focus-toggle]");
    for (var k = 0; k < focusToggleBtns.length; k++) {
      focusToggleBtns[k].setAttribute("aria-pressed", currentSettings.focusMode ? "true" : "false");
    }
  }

  function initComfortMode() {
    applySettings(currentSettings, false);

    var dialog = document.getElementById("comfort-dialog");

    /* باز کردن پنجره حالت راحتی */
    var openers = document.querySelectorAll("[data-comfort-open]");
    for (var i = 0; i < openers.length; i++) {
      openers[i].addEventListener("click", function (ev) {
        if (!dialog) return;
        dialogOpener = ev.currentTarget;
        if (typeof dialog.showModal === "function") {
          dialog.showModal();
        } else {
          dialog.setAttribute("open", "");
        }
        var firstBtn = dialog.querySelector("[data-setting-theme]");
        if (firstBtn) firstBtn.focus();
      });
    }

    /* بستن پنجره حالت راحتی */
    var closers = document.querySelectorAll("[data-comfort-close]");
    for (var c = 0; c < closers.length; c++) {
      closers[c].addEventListener("click", function () {
        closeComfortDialog(dialog);
      });
    }

    if (dialog) {
      dialog.addEventListener("click", function (ev) {
        if (ev.target === dialog) {
          closeComfortDialog(dialog);
        }
      });
      dialog.addEventListener("close", function () {
        if (dialogOpener && typeof dialogOpener.focus === "function") {
          dialogOpener.focus();
        }
        dialogOpener = null;
      });
    }

    /* بازنشانی تنظیمات به حالت پیش‌فرض */
    var resetBtn = document.getElementById("comfort-reset-btn");
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        try {
          window.localStorage.removeItem(STORAGE_KEY);
        } catch (_) {
          /* نادیده بگیر */
        }
        var prefersDark =
          window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        var prefersReduce =
          window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        applySettings(
          {
            theme: prefersDark ? "dark" : "light",
            fontSize: "md",
            reduceMotion: prefersReduce,
            focusMode: false
          },
          false
        );
        showSavedNotice();
      });
    }

    /* دکمه سریع تاریک/روشن */
    var themeButtons = document.querySelectorAll("[data-theme-quick-toggle]");
    for (var tb = 0; tb < themeButtons.length; tb++) {
      themeButtons[tb].addEventListener("click", function () {
        applySettings(
          {
            theme: currentSettings.theme === "dark" ? "light" : "dark",
            fontSize: currentSettings.fontSize,
            reduceMotion: currentSettings.reduceMotion,
            focusMode: currentSettings.focusMode
          },
          true
        );
      });
    }

    /* گزینه‌های تم */
    var themeOptions = document.querySelectorAll("[data-setting-theme]");
    for (var to = 0; to < themeOptions.length; to++) {
      themeOptions[to].addEventListener("click", function (ev) {
        var val = ev.currentTarget.getAttribute("data-setting-theme");
        applySettings(
          {
            theme: val,
            fontSize: currentSettings.fontSize,
            reduceMotion: currentSettings.reduceMotion,
            focusMode: currentSettings.focusMode
          },
          true
        );
      });
    }

    /* گزینه‌های اندازه متن */
    var fontOptions = document.querySelectorAll("[data-setting-font]");
    for (var fo = 0; fo < fontOptions.length; fo++) {
      fontOptions[fo].addEventListener("click", function (ev) {
        var val = ev.currentTarget.getAttribute("data-setting-font");
        applySettings(
          {
            theme: currentSettings.theme,
            fontSize: val,
            reduceMotion: currentSettings.reduceMotion,
            focusMode: currentSettings.focusMode
          },
          true
        );
      });
    }

    /* کلید کاهش حرکت */
    var motionSwitch = document.getElementById("setting-reduce-motion");
    if (motionSwitch) {
      motionSwitch.addEventListener("change", function () {
        applySettings(
          {
            theme: currentSettings.theme,
            fontSize: currentSettings.fontSize,
            reduceMotion: motionSwitch.checked,
            focusMode: currentSettings.focusMode
          },
          true
        );
      });
    }

    /* کلید حالت تمرکز */
    var focusSwitch = document.getElementById("setting-focus-mode");
    if (focusSwitch) {
      focusSwitch.addEventListener("change", function () {
        applySettings(
          {
            theme: currentSettings.theme,
            fontSize: currentSettings.fontSize,
            reduceMotion: currentSettings.reduceMotion,
            focusMode: focusSwitch.checked
          },
          true
        );
      });
    }

    /* دکمه‌های سریع ورود و خروج از حالت تمرکز */
    var focusToggleBtns = document.querySelectorAll("[data-focus-toggle]");
    for (var fb = 0; fb < focusToggleBtns.length; fb++) {
      focusToggleBtns[fb].addEventListener("click", function () {
        applySettings(
          {
            theme: currentSettings.theme,
            fontSize: currentSettings.fontSize,
            reduceMotion: currentSettings.reduceMotion,
            focusMode: !currentSettings.focusMode
          },
          true
        );
      });
    }

    var focusExitBtns = document.querySelectorAll("[data-focus-exit]");
    for (var fe = 0; fe < focusExitBtns.length; fe++) {
      focusExitBtns[fe].addEventListener("click", function () {
        applySettings(
          {
            theme: currentSettings.theme,
            fontSize: currentSettings.fontSize,
            reduceMotion: currentSettings.reduceMotion,
            focusMode: false
          },
          true
        );
      });
    }

    /* کلید Escape برای خروج از حالت تمرکز وقتی پنجره راحتی باز نیست */
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape" && currentSettings.focusMode) {
        if (!dialog || !dialog.hasAttribute("open")) {
          applySettings(
            {
              theme: currentSettings.theme,
              fontSize: currentSettings.fontSize,
              reduceMotion: currentSettings.reduceMotion,
              focusMode: false
            },
            true
          );
        }
      }
    });

    syncComfortControls();
  }

  function closeComfortDialog(dialog) {
    if (!dialog) return;
    if (typeof dialog.close === "function" && dialog.open) {
      dialog.close();
    } else {
      dialog.removeAttribute("open");
      if (dialogOpener && typeof dialogOpener.focus === "function") {
        dialogOpener.focus();
      }
      dialogOpener = null;
    }
  }

  /* ------------------------------------------------------------------------
     ۲. رندر فرمول‌های ریاضی با KaTeX (همیشه چپ‌به‌راست)
     ------------------------------------------------------------------------ */

  function renderMathIn(rootEl) {
    var scope = rootEl || document;
    var displayNodes = scope.querySelectorAll("[data-math-display]");
    var inlineNodes = scope.querySelectorAll("[data-math]");

    function renderNode(el, displayMode) {
      var tex = displayMode
        ? el.getAttribute("data-math-display") || el.textContent
        : el.getAttribute("data-math") || el.textContent;
      if (!tex) return;
      el.setAttribute("dir", "ltr");

      if (window.katex && typeof window.katex.render === "function") {
        try {
          window.katex.render(tex.trim(), el, {
            displayMode: displayMode,
            throwOnError: false,
            strict: "ignore",
            output: "htmlAndMathml"
          });
        } catch (_) {
          el.textContent = tex;
        }
      } else {
        el.textContent = tex;
      }
    }

    for (var i = 0; i < displayNodes.length; i++) {
      renderNode(displayNodes[i], true);
    }
    for (var j = 0; j < inlineNodes.length; j++) {
      renderNode(inlineNodes[j], false);
    }
  }

  /* ------------------------------------------------------------------------
     ۳. مدیریت ماژول‌های درس (هوشمند و غیرتکراری)
     ------------------------------------------------------------------------ */

  function initLessonModules() {
    var sections = document.querySelectorAll(".lesson-section[data-module]");
    if (!sections.length) return;

    /* ساخت خودکار فهرست بخش‌ها بر اساس ماژول‌های موجود در همین صفحه */
    var tocList = document.getElementById("lesson-toc-list");
    var tocWrap = document.getElementById("lesson-toc");
    if (tocList && tocWrap) {
      if (sections.length < 2) {
        tocWrap.hidden = true;
      } else {
        var frag = document.createDocumentFragment();
        for (var i = 0; i < sections.length; i++) {
          var sec = sections[i];
          if (!sec.id) {
            sec.id = "section-" + (sec.getAttribute("data-module") || i);
          }
          var modKey = sec.getAttribute("data-module");
          var label =
            sec.getAttribute("data-title") ||
            MODULE_LABELS[modKey] ||
            "بخش " + toFaDigits(i + 1);

          var li = document.createElement("li");
          var a = document.createElement("a");
          a.className = "lesson-toc__link";
          a.href = "#" + sec.id;
          a.textContent = label;
          li.appendChild(a);
          frag.appendChild(li);
        }
        tocList.innerHTML = "";
        tocList.appendChild(frag);
      }
    }

    /* ماژول مثال گام‌به‌گام تعاملی (اختیاری با data-interactive="true") */
    initInteractiveSteps();

    /* دکمه‌های نمایش پاسخ تمرین‌ها */
    initRevealToggles();

    /* تمرین‌های چهارگزینه‌ای با بازخورد فوری */
    initMcqExercises();

    /* درس‌های مرتبط از lessons.js */
    initRelatedLessons();
  }

  function initInteractiveSteps() {
    var stepModules = document.querySelectorAll(
      '.lesson-section[data-module="steps"][data-interactive="true"]'
    );

    for (var m = 0; m < stepModules.length; m++) {
      (function (moduleEl) {
        var list = moduleEl.querySelector(".steps-list");
        if (!list) return;
        var items = list.querySelectorAll(".step-item");
        if (items.length < 2) return;

        var visibleCount = 1;

        var toolbar = document.createElement("div");
        toolbar.className = "steps-toolbar";
        toolbar.innerHTML =
          '<span class="steps-counter" aria-live="polite"></span>' +
          '<div class="header-nav">' +
          '<button type="button" class="btn btn--sm btn--subtle" data-step-next>گام بعدی</button>' +
          '<button type="button" class="btn btn--sm" data-step-all>نمایش همه مراحل</button>' +
          "</div>";

        var content = moduleEl.querySelector(".lesson-section__content");
        if (content) {
          content.insertBefore(toolbar, list);
        }

        var counterEl = toolbar.querySelector(".steps-counter");
        var nextBtn = toolbar.querySelector("[data-step-next]");
        var allBtn = toolbar.querySelector("[data-step-all]");

        function updateView() {
          for (var i = 0; i < items.length; i++) {
            if (i < visibleCount) {
              items[i].classList.remove("is-step-hidden");
            } else {
              items[i].classList.add("is-step-hidden");
            }
          }
          counterEl.textContent =
            "نمایش " +
            toFaDigits(Math.min(visibleCount, items.length)) +
            " از " +
            toFaDigits(items.length) +
            " گام";

          if (visibleCount >= items.length) {
            nextBtn.textContent = "شروع دوباره";
            allBtn.hidden = true;
          } else {
            nextBtn.textContent = "گام بعدی";
            allBtn.hidden = false;
          }
        }

        nextBtn.addEventListener("click", function () {
          if (visibleCount >= items.length) {
            visibleCount = 1;
          } else {
            visibleCount += 1;
          }
          updateView();
        });

        allBtn.addEventListener("click", function () {
          visibleCount = items.length;
          updateView();
        });

        updateView();
      })(stepModules[m]);
    }
  }

  function initRevealToggles() {
    var buttons = document.querySelectorAll("[data-reveal-toggle]");
    for (var i = 0; i < buttons.length; i++) {
      (function (btn) {
        var targetId = btn.getAttribute("data-reveal-toggle");
        var target = document.getElementById(targetId);
        if (!target) return;

        btn.setAttribute("aria-controls", targetId);
        var isOpen = !target.hidden;
        btn.setAttribute("aria-expanded", isOpen ? "true" : "false");

        btn.addEventListener("click", function () {
          var nowOpen = target.hidden;
          target.hidden = !nowOpen;
          btn.setAttribute("aria-expanded", nowOpen ? "true" : "false");
          var openLabel = btn.getAttribute("data-label-open") || "پنهان کردن پاسخ";
          var closedLabel = btn.getAttribute("data-label-closed") || "مشاهده پاسخ و راه‌حل";
          btn.textContent = nowOpen ? openLabel : closedLabel;
        });
      })(buttons[i]);
    }
  }

  function initMcqExercises() {
    var exercises = document.querySelectorAll("[data-mcq]");
    for (var i = 0; i < exercises.length; i++) {
      (function (box) {
        var options = box.querySelectorAll(".mcq-option");
        var feedback = box.querySelector(".mcq-feedback");
        if (!options.length || !feedback) return;

        for (var j = 0; j < options.length; j++) {
          options[j].addEventListener("click", function (ev) {
            var chosen = ev.currentTarget;
            var isCorrect = chosen.getAttribute("data-correct") === "true";

            for (var k = 0; k < options.length; k++) {
              options[k].classList.remove("is-correct", "is-wrong");
            }

            feedback.hidden = false;
            feedback.classList.remove("is-correct", "is-wrong");

            if (isCorrect) {
              chosen.classList.add("is-correct");
              feedback.classList.add("is-correct");
              var okMsg =
                chosen.getAttribute("data-feedback") ||
                "درست است! پاسخ انتخابی شما دقیق است.";
              feedback.textContent = okMsg;
            } else {
              chosen.classList.add("is-wrong");
              feedback.classList.add("is-wrong");
              var errMsg =
                chosen.getAttribute("data-feedback") ||
                "این گزینه درست نیست؛ یک بار دیگر علامت‌ها و مقادیر را بررسی کنید.";
              feedback.textContent = errMsg;
            }
          });
        }
      })(exercises[i]);
    }
  }

  function initRelatedLessons() {
    var host = document.getElementById("related-lessons-list");
    var wrap = document.getElementById("related-lessons");
    if (!host || !wrap || !Array.isArray(window.MATH_LESSONS)) return;

    var currentSlug = document.body.getAttribute("data-lesson-slug") || "";
    var others = window.MATH_LESSONS.filter(function (item) {
      return item.slug !== currentSlug;
    });

    if (!others.length) {
      host.innerHTML =
        '<a class="related-link" href="../index.html">' +
        '<span class="related-link__title">بازگشت به فهرست درس‌ها</span>' +
        '<span class="related-link__meta">مشاهده همه مباحث و جست‌وجو در درس‌ها</span>' +
        "</a>";
      return;
    }

    var html = "";
    for (var i = 0; i < others.length; i++) {
      var item = others[i];
      html +=
        '<a class="related-link" href="../' +
        escapeHtml(item.file) +
        '">' +
        '<span class="related-link__title">' +
        escapeHtml(item.title) +
        "</span>" +
        '<span class="related-link__meta">' +
        escapeHtml(item.topic) +
        " · " +
        escapeHtml(item.grade) +
        "</span>" +
        "</a>";
    }
    host.innerHTML = html;
  }

  /* ------------------------------------------------------------------------
     ۴. صفحه اصلی: فهرست درس‌ها و جست‌وجوی زنده فارسی (index.html)
     ------------------------------------------------------------------------ */

  function initCatalogPage() {
    var grid = document.getElementById("lesson-catalog-grid");
    if (!grid) return;

    var lessons = Array.isArray(window.MATH_LESSONS) ? window.MATH_LESSONS : [];
    var searchInput = document.getElementById("lesson-search-input");
    var clearBtn = document.getElementById("lesson-search-clear");
    var countEl = document.getElementById("catalog-count");
    var emptyEl = document.getElementById("catalog-empty");
    var resetEmptyBtn = document.getElementById("catalog-empty-reset");
    var topicFiltersHost = document.getElementById("topic-filters");
    var typeFiltersHost = document.getElementById("type-filters");

    var state = {
      query: "",
      topic: "all",
      lessonType: "all"
    };

    var topics = [];
    var types = [];

    for (var i = 0; i < lessons.length; i++) {
      if (lessons[i].topic && topics.indexOf(lessons[i].topic) === -1) {
        topics.push(lessons[i].topic);
      }
      if (
        lessons[i].lessonType &&
        !types.some(function (t) {
          return t.id === lessons[i].lessonType;
        })
      ) {
        types.push({
          id: lessons[i].lessonType,
          label: lessons[i].lessonTypeLabel || lessons[i].lessonType
        });
      }
    }

    function renderFilterChips() {
      if (topicFiltersHost) {
        var tHtml =
          '<span class="filter-group__label">مبحث:</span>' +
          '<button type="button" class="chip-btn" data-filter-topic="all" aria-pressed="true">همه</button>';
        for (var t = 0; t < topics.length; t++) {
          tHtml +=
            '<button type="button" class="chip-btn" data-filter-topic="' +
            escapeHtml(topics[t]) +
            '" aria-pressed="false">' +
            escapeHtml(topics[t]) +
            "</button>";
        }
        topicFiltersHost.innerHTML = tHtml;

        topicFiltersHost.addEventListener("click", function (ev) {
          var btn = ev.target.closest("[data-filter-topic]");
          if (!btn) return;
          state.topic = btn.getAttribute("data-filter-topic");
          syncPressed(topicFiltersHost, "data-filter-topic", state.topic);
          renderCatalog();
        });
      }

      if (typeFiltersHost) {
        var yHtml =
          '<span class="filter-group__label">نوع درس:</span>' +
          '<button type="button" class="chip-btn" data-filter-type="all" aria-pressed="true">همه</button>';
        for (var y = 0; y < types.length; y++) {
          yHtml +=
            '<button type="button" class="chip-btn" data-filter-type="' +
            escapeHtml(types[y].id) +
            '" aria-pressed="false">' +
            escapeHtml(types[y].label) +
            "</button>";
        }
        typeFiltersHost.innerHTML = yHtml;

        typeFiltersHost.addEventListener("click", function (ev) {
          var btn = ev.target.closest("[data-filter-type]");
          if (!btn) return;
          state.lessonType = btn.getAttribute("data-filter-type");
          syncPressed(typeFiltersHost, "data-filter-type", state.lessonType);
          renderCatalog();
        });
      }
    }

    function syncPressed(host, attr, activeValue) {
      var btns = host.querySelectorAll("[" + attr + "]");
      for (var i = 0; i < btns.length; i++) {
        btns[i].setAttribute(
          "aria-pressed",
          btns[i].getAttribute(attr) === activeValue ? "true" : "false"
        );
      }
    }

    function matchesLesson(lesson) {
      if (state.topic !== "all" && lesson.topic !== state.topic) {
        return false;
      }
      if (state.lessonType !== "all" && lesson.lessonType !== state.lessonType) {
        return false;
      }
      if (!state.query) return true;

      var haystack = normalizePersian(
        [
          lesson.title,
          lesson.summary,
          lesson.topic,
          lesson.grade,
          lesson.lessonTypeLabel,
          (lesson.tags || []).join(" ")
        ].join(" ")
      );
      var terms = normalizePersian(state.query).split(" ");
      for (var i = 0; i < terms.length; i++) {
        if (terms[i] && haystack.indexOf(terms[i]) === -1) {
          return false;
        }
      }
      return true;
    }

    function renderCatalog() {
      var filtered = lessons.filter(matchesLesson);
      var faCount = toFaDigits(filtered.length);

      if (countEl) {
        countEl.textContent =
          filtered.length === 1
            ? "۱ درس"
            : faCount + " درس آماده مطالعه";
      }

      if (!filtered.length) {
        grid.innerHTML = "";
        if (emptyEl) emptyEl.hidden = false;
        return;
      }

      if (emptyEl) emptyEl.hidden = true;

      var cards = "";
      for (var i = 0; i < filtered.length; i++) {
        var item = filtered[i];
        var modulePills = "";
        var secList = item.sections || [];
        for (var s = 0; s < secList.length; s++) {
          var secLabel = MODULE_LABELS[secList[s]] || secList[s];
          modulePills += '<span class="module-pill">' + escapeHtml(secLabel) + "</span>";
        }

        var graphBadge = item.hasGraph
          ? '<span class="badge badge--warm">نمودار تعاملی</span>'
          : "";

        cards +=
          '<article class="lesson-card">' +
          '<div class="lesson-card__top">' +
          '<div class="lesson-card__badges">' +
          '<span class="badge badge--accent">' + escapeHtml(item.topic) + "</span>" +
          '<span class="badge">' + escapeHtml(item.grade) + "</span>" +
          graphBadge +
          "</div>" +
          '<span class="badge">' + escapeHtml(item.lessonTypeLabel || "") + "</span>" +
          "</div>" +
          '<h2 class="lesson-card__title">' +
          '<a href="./' + escapeHtml(item.file) + '">' + escapeHtml(item.title) + "</a>" +
          "</h2>" +
          '<p class="lesson-card__summary">' + escapeHtml(item.summary) + "</p>" +
          '<div class="lesson-card__modules" aria-label="بخش‌های این درس">' +
          modulePills +
          "</div>" +
          '<div class="lesson-card__footer">' +
          '<span class="lesson-card__date">به‌روزرسانی: ' + escapeHtml(item.updatedAt || "—") + "</span>" +
          '<a class="btn btn--sm btn--primary" href="./' + escapeHtml(item.file) + '">خواندن درس</a>' +
          "</div>" +
          "</article>";
      }

      grid.innerHTML = cards;
    }

    function resetAllFilters() {
      state.query = "";
      state.topic = "all";
      state.lessonType = "all";
      if (searchInput) searchInput.value = "";
      if (clearBtn) clearBtn.hidden = true;
      if (topicFiltersHost) syncPressed(topicFiltersHost, "data-filter-topic", "all");
      if (typeFiltersHost) syncPressed(typeFiltersHost, "data-filter-type", "all");
      renderCatalog();
      if (searchInput) searchInput.focus();
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        state.query = searchInput.value;
        if (clearBtn) clearBtn.hidden = !state.query.length;
        renderCatalog();
      });
    }

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        state.query = "";
        if (searchInput) {
          searchInput.value = "";
          searchInput.focus();
        }
        clearBtn.hidden = true;
        renderCatalog();
      });
    }

    if (resetEmptyBtn) {
      resetEmptyBtn.addEventListener("click", resetAllFilters);
    }

    var focusSearchBtns = document.querySelectorAll("[data-focus-search]");
    var controlsSection = document.getElementById("catalog-controls");
    for (var fs = 0; fs < focusSearchBtns.length; fs++) {
      focusSearchBtns[fs].addEventListener("click", function () {
        if (controlsSection && typeof controlsSection.scrollIntoView === "function") {
          controlsSection.scrollIntoView({ behavior: "smooth", block: "start" });
        }
        if (searchInput) {
          window.setTimeout(function () {
            searchInput.focus();
          }, 120);
        }
      });
    }

    renderFilterChips();
    renderCatalog();
  }

  /* ------------------------------------------------------------------------
     ۵. بارگذاری مشروط JSXGraph — فقط در صفحه‌های نموداردار!
     ------------------------------------------------------------------------ */

  var jsxGraphPromise = null;
  var activeGraphRenderers = [];

  function loadJsxGraphAssets() {
    if (window.JXG) return Promise.resolve(window.JXG);
    if (jsxGraphPromise) return jsxGraphPromise;

    var root = document.documentElement.getAttribute("data-root") || "./";

    jsxGraphPromise = new Promise(function (resolve, reject) {
      if (!document.getElementById("jsxgraph-vendor-css")) {
        var link = document.createElement("link");
        link.id = "jsxgraph-vendor-css";
        link.rel = "stylesheet";
        link.href = root + "vendor/jsxgraph/jsxgraph.css";
        document.head.appendChild(link);
      }

      var existingScript = document.getElementById("jsxgraph-vendor-js");
      if (existingScript && window.JXG) {
        resolve(window.JXG);
        return;
      }

      var script = existingScript || document.createElement("script");
      script.id = "jsxgraph-vendor-js";
      script.src = root + "vendor/jsxgraph/jsxgraphcore.js";
      script.async = true;
      script.onload = function () {
        if (window.JXG) resolve(window.JXG);
        else reject(new Error("JXG not found"));
      };
      script.onerror = function () {
        reject(new Error("Failed to load JSXGraph"));
      };
      if (!existingScript) {
        document.head.appendChild(script);
      }
    });

    return jsxGraphPromise;
  }

  function getGraphPalette() {
    var styles = getComputedStyle(document.documentElement);
    function readVar(name, fallback) {
      var v = styles.getPropertyValue(name);
      return v ? v.trim() : fallback;
    }
    return {
      bg: readVar("--graph-bg", "#fcf9f3"),
      grid: readVar("--graph-grid", "#e4d9c6"),
      axis: readVar("--graph-axis", "#6b5f53"),
      text: readVar("--graph-text", "#241f1a"),
      curve: readVar("--graph-curve", "#2b5c59"),
      secondary: readVar("--graph-secondary", "#8a4f20"),
      point: readVar("--graph-point", "#8a4f20"),
      guide: readVar("--graph-guide", "#9b8d7d")
    };
  }

  function createResponsiveBoard(JXG, container, bounds) {
    var width = Math.max(240, Math.floor(container.clientWidth || 300));
    var height = Math.max(240, Math.floor(container.clientHeight || width * 0.85));

    var palette = getGraphPalette();
    var board = JXG.JSXGraph.initBoard(container.id, {
      boundingbox: bounds,
      axis: false,
      showCopyright: false,
      showNavigation: false,
      pan: { enabled: false },
      zoom: { enabled: false },
      renderer: "svg",
      keepaspectratio: false
    });

    board.resizeContainer(width, height, true);

    /* شبکه و محورهای مختصات هماهنگ با تم گرم */
    var grid = board.create(
      "grid",
      [],
      {
        majorStep: [1, 1],
        strokeColor: palette.grid,
        strokeOpacity: 0.85,
        strokeWidth: 1
      }
    );

    var xAxis = board.create(
      "axis",
      [[0, 0], [1, 0]],
      {
        strokeColor: palette.axis,
        highlight: false,
        ticks: {
          strokeColor: palette.axis,
          label: { strokeColor: palette.text, fontSize: 11 },
          minorTicks: 0,
          insertTicks: false,
          ticksDistance: 1
        }
      }
    );

    var yAxis = board.create(
      "axis",
      [[0, 0], [0, 1]],
      {
        strokeColor: palette.axis,
        highlight: false,
        ticks: {
          strokeColor: palette.axis,
          label: { strokeColor: palette.text, fontSize: 11 },
          minorTicks: 0,
          insertTicks: false,
          ticksDistance: 1
        }
      }
    );

    function applyTheme() {
      var p = getGraphPalette();
      container.style.backgroundColor = p.bg;
      grid.setAttribute({ strokeColor: p.grid });
      xAxis.setAttribute({
        strokeColor: p.axis,
        ticks: { strokeColor: p.axis, label: { strokeColor: p.text } }
      });
      yAxis.setAttribute({
        strokeColor: p.axis,
        ticks: { strokeColor: p.axis, label: { strokeColor: p.text } }
      });
      return p;
    }

    if (typeof ResizeObserver === "function") {
      var resizeRaf = null;
      var ro = new ResizeObserver(function () {
        if (resizeRaf) window.cancelAnimationFrame(resizeRaf);
        resizeRaf = window.requestAnimationFrame(function () {
          var rawW = Math.floor(container.clientWidth || 0);
          var rawH = Math.floor(container.clientHeight || 0);
          if (rawW < 100 || rawH < 100) return;
          if (rawW !== container._lastW || rawH !== container._lastH) {
            container._lastW = rawW;
            container._lastH = rawH;
            board.resizeContainer(rawW, rawH, true);
          }
        });
      });
      container._lastW = width;
      container._lastH = height;
      ro.observe(container);
    }

    return {
      board: board,
      applyTheme: applyTheme
    };
  }

  function initQuadraticVertexGraph(JXG, host) {
    var bounds = [
      Number(host.getAttribute("data-xmin") || -3),
      Number(host.getAttribute("data-ymax") || 6),
      Number(host.getAttribute("data-xmax") || 7),
      Number(host.getAttribute("data-ymin") || -4)
    ];
    var initA = Number(host.getAttribute("data-a") || 1);
    var initB = Number(host.getAttribute("data-b") || -4);
    var initC = Number(host.getAttribute("data-c") || 3);

    var ctx = createResponsiveBoard(JXG, host, bounds);
    var board = ctx.board;
    var palette = getGraphPalette();

    var state = { a: initA, b: initB, c: initC };

    var curve = board.create(
      "functiongraph",
      [
        function (x) {
          return state.a * x * x + state.b * x + state.c;
        },
        bounds[0],
        bounds[2]
      ],
      {
        strokeColor: palette.curve,
        strokeWidth: 2.6,
        highlight: false
      }
    );

    var symPtBottom = board.create(
      "point",
      [
        function () {
          return -state.b / (2 * state.a);
        },
        function () {
          return bounds[3];
        }
      ],
      { visible: false, fixed: true, highlight: false }
    );

    var symPtTop = board.create(
      "point",
      [
        function () {
          return -state.b / (2 * state.a);
        },
        function () {
          return bounds[1];
        }
      ],
      { visible: false, fixed: true, highlight: false }
    );

    var symLine = board.create("segment", [symPtBottom, symPtTop], {
      strokeColor: palette.guide,
      strokeWidth: 1.5,
      dash: 2,
      fixed: true,
      highlight: false,
      withLabel: false
    });

    var vertexPt = board.create(
      "point",
      [
        function () {
          return -state.b / (2 * state.a);
        },
        function () {
          var h = -state.b / (2 * state.a);
          return state.a * h * h + state.b * h + state.c;
        }
      ],
      {
        name: "S",
        size: 4,
        strokeColor: palette.point,
        fillColor: palette.point,
        label: { strokeColor: palette.text, fontSize: 12, offset: [8, 8] },
        fixed: true,
        highlight: false
      }
    );

    /* دو نقطه برای ریشه‌های حقیقی در صورت وجود */
    function rootX(sign) {
      var disc = state.b * state.b - 4 * state.a * state.c;
      if (disc < 0) return NaN;
      return (-state.b + sign * Math.sqrt(disc)) / (2 * state.a);
    }

    var root1 = board.create(
      "point",
      [
        function () {
          return rootX(-1);
        },
        0
      ],
      {
        name: "",
        size: 3,
        strokeColor: palette.secondary,
        fillColor: palette.secondary,
        fixed: true,
        highlight: false,
        visible: function () {
          return state.b * state.b - 4 * state.a * state.c >= 0;
        }
      }
    );

    var root2 = board.create(
      "point",
      [
        function () {
          return rootX(1);
        },
        0
      ],
      {
        name: "",
        size: 3,
        strokeColor: palette.secondary,
        fillColor: palette.secondary,
        fixed: true,
        highlight: false,
        visible: function () {
          return state.b * state.b - 4 * state.a * state.c >= 0;
        }
      }
    );

    var ctrlA = document.getElementById(host.id + "-ctrl-a");
    var ctrlB = document.getElementById(host.id + "-ctrl-b");
    var ctrlC = document.getElementById(host.id + "-ctrl-c");
    var valA = document.getElementById(host.id + "-val-a");
    var valB = document.getElementById(host.id + "-val-b");
    var valC = document.getElementById(host.id + "-val-c");
    var outEq = document.getElementById(host.id + "-out-eq");
    var outVertex = document.getElementById(host.id + "-out-vertex");
    var outAxis = document.getElementById(host.id + "-out-axis");
    var outRoots = document.getElementById(host.id + "-out-roots");
    var resetBtn = document.getElementById(host.id + "-reset");

    function formatSigned(coef, variable) {
      if (coef === 0) return "";
      var sign = coef > 0 ? " + " : " - ";
      var abs = Math.abs(coef);
      if (variable && abs === 1) return sign + variable;
      return sign + formatNum(abs) + (variable || "");
    }

    function formatEquation(a, b, c) {
      var res = "";
      if (a === -1) res += "-x^2";
      else if (a === 1) res += "x^2";
      else res += formatNum(a) + "x^2";
      res += formatSigned(b, "x");
      res += formatSigned(c, "");
      return "y = " + res;
    }

    function updateUI() {
      if (valA) valA.textContent = formatNum(state.a);
      if (valB) valB.textContent = formatNum(state.b);
      if (valC) valC.textContent = formatNum(state.c);

      var h = -state.b / (2 * state.a);
      var k = state.a * h * h + state.b * h + state.c;
      var disc = state.b * state.b - 4 * state.a * state.c;

      if (outEq) outEq.textContent = formatEquation(state.a, state.b, state.c);
      if (outVertex) outVertex.textContent = "(" + formatNum(h) + ", " + formatNum(k) + ")";
      if (outAxis) outAxis.textContent = "x = " + formatNum(h);

      if (outRoots) {
        if (disc < 0) {
          outRoots.textContent = "بدون ریشه حقیقی (Δ = " + formatNum(disc) + ")";
        } else if (Math.abs(disc) < 1e-9) {
          outRoots.textContent = "یک ریشه: x = " + formatNum(h);
        } else {
          var r1 = (-state.b - Math.sqrt(disc)) / (2 * state.a);
          var r2 = (-state.b + Math.sqrt(disc)) / (2 * state.a);
          var lo = Math.min(r1, r2);
          var hi = Math.max(r1, r2);
          outRoots.textContent = formatNum(lo) + " , " + formatNum(hi);
        }
      }

      board.update();
    }

    function onSlide() {
      if (ctrlA) {
        var parsedA = Number(ctrlA.value);
        if (parsedA === 0) {
          parsedA = state.a >= 0 ? 0.5 : -0.5;
          ctrlA.value = String(parsedA);
        }
        state.a = parsedA;
      }
      if (ctrlB) state.b = Number(ctrlB.value);
      if (ctrlC) state.c = Number(ctrlC.value);
      updateUI();
    }

    if (ctrlA) ctrlA.addEventListener("input", onSlide);
    if (ctrlB) ctrlB.addEventListener("input", onSlide);
    if (ctrlC) ctrlC.addEventListener("input", onSlide);

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        state.a = initA;
        state.b = initB;
        state.c = initC;
        if (ctrlA) ctrlA.value = String(initA);
        if (ctrlB) ctrlB.value = String(initB);
        if (ctrlC) ctrlC.value = String(initC);
        updateUI();
      });
    }

    activeGraphRenderers.push(function () {
      var p = ctx.applyTheme();
      curve.setAttribute({ strokeColor: p.curve });
      symLine.setAttribute({ strokeColor: p.guide });
      vertexPt.setAttribute({
        strokeColor: p.point,
        fillColor: p.point,
        label: { strokeColor: p.text }
      });
      root1.setAttribute({ strokeColor: p.secondary, fillColor: p.secondary });
      root2.setAttribute({ strokeColor: p.secondary, fillColor: p.secondary });
      board.update();
    });

    updateUI();
  }

  function initLinearFunctionGraph(JXG, host) {
    var bounds = [
      Number(host.getAttribute("data-xmin") || -5),
      Number(host.getAttribute("data-ymax") || 5),
      Number(host.getAttribute("data-xmax") || 5),
      Number(host.getAttribute("data-ymin") || -5)
    ];
    var initM = Number(host.getAttribute("data-m") || 1);
    var initB = Number(host.getAttribute("data-b") || 1);

    var ctx = createResponsiveBoard(JXG, host, bounds);
    var board = ctx.board;
    var palette = getGraphPalette();
    var state = { m: initM, b: initB };

    var lineP1 = board.create(
      "point",
      [
        function () {
          return bounds[0];
        },
        function () {
          return state.m * bounds[0] + state.b;
        }
      ],
      { visible: false, fixed: true, highlight: false }
    );
    var lineP2 = board.create(
      "point",
      [
        function () {
          return bounds[2];
        },
        function () {
          return state.m * bounds[2] + state.b;
        }
      ],
      { visible: false, fixed: true, highlight: false }
    );
    var line = board.create("segment", [lineP1, lineP2], {
      strokeColor: palette.curve,
      strokeWidth: 2.6,
      highlight: false,
      fixed: true
    });

    var yInt = board.create(
      "point",
      [
        0,
        function () {
          return state.b;
        }
      ],
      {
        name: "y(0)",
        size: 3.5,
        strokeColor: palette.point,
        fillColor: palette.point,
        fixed: true,
        highlight: false
      }
    );

    var xInt = board.create(
      "point",
      [
        function () {
          return state.m === 0 ? NaN : -state.b / state.m;
        },
        0
      ],
      {
        name: "x0",
        size: 3.5,
        strokeColor: palette.secondary,
        fillColor: palette.secondary,
        fixed: true,
        highlight: false,
        visible: function () {
          return state.m !== 0;
        }
      }
    );

    var ctrlM = document.getElementById(host.id + "-ctrl-m");
    var ctrlB = document.getElementById(host.id + "-ctrl-b");
    var valM = document.getElementById(host.id + "-val-m");
    var valB = document.getElementById(host.id + "-val-b");

    function updateUI() {
      if (valM) valM.textContent = formatNum(state.m);
      if (valB) valB.textContent = formatNum(state.b);
      board.update();
    }

    function onSlide() {
      if (ctrlM) state.m = Number(ctrlM.value);
      if (ctrlB) state.b = Number(ctrlB.value);
      updateUI();
    }

    if (ctrlM) ctrlM.addEventListener("input", onSlide);
    if (ctrlB) ctrlB.addEventListener("input", onSlide);

    activeGraphRenderers.push(function () {
      var p = ctx.applyTheme();
      line.setAttribute({ strokeColor: p.curve });
      yInt.setAttribute({ strokeColor: p.point, fillColor: p.point });
      xInt.setAttribute({ strokeColor: p.secondary, fillColor: p.secondary });
      board.update();
    });

    updateUI();
  }

  function initMathGraphs() {
    var hosts = document.querySelectorAll("[data-graph]");
    if (!hosts.length) {
      /* صفحه بدون نمودار است؛ JSXGraph اصلاً بارگذاری نمی‌شود */
      return;
    }

    loadJsxGraphAssets()
      .then(function (JXG) {
        for (var i = 0; i < hosts.length; i++) {
          var host = hosts[i];
          var loader = host.parentElement
            ? host.parentElement.querySelector(".graph-loading")
            : null;
          var graphType = host.getAttribute("data-graph-type");

          if (graphType === "quadratic-vertex") {
            initQuadraticVertexGraph(JXG, host);
          } else if (graphType === "linear-function") {
            initLinearFunctionGraph(JXG, host);
          } else if (typeof window.initCustomMathGraph === "function") {
            var customBounds = [
              Number(host.getAttribute("data-xmin") || -5),
              Number(host.getAttribute("data-ymax") || 5),
              Number(host.getAttribute("data-xmax") || 5),
              Number(host.getAttribute("data-ymin") || -5)
            ];
            var customCtx = createResponsiveBoard(JXG, host, customBounds);
            window.initCustomMathGraph(customCtx.board, host, JXG);
          }

          if (loader) loader.hidden = true;
        }

        window.addEventListener("math:themechange", function () {
          for (var r = 0; r < activeGraphRenderers.length; r++) {
            activeGraphRenderers[r]();
          }
        });
      })
      .catch(function () {
        for (var j = 0; j < hosts.length; j++) {
          var host = hosts[j];
          var loader = host.parentElement
            ? host.parentElement.querySelector(".graph-loading")
            : null;
          if (loader) {
            loader.textContent =
              "بارگذاری نمودار ممکن نشد. صفحه را دوباره باز کنید.";
          }
        }
      });
  }

  /* ------------------------------------------------------------------------
     راه‌اندازی مشترک
     ------------------------------------------------------------------------ */

  function boot() {
    initComfortMode();
    renderMathIn(document);
    initLessonModules();
    initCatalogPage();
    initMathGraphs();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
