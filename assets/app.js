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

  var comfortModeBound = false;

  function initComfortMode() {
    applySettings(currentSettings, false);

    /* سربرگ و پنجره‌ی تنظیمات بیرون از <main> هستند و با جابه‌جایی صفحه عوض نمی‌شوند؛
       پس شنونده‌ها فقط یک بار بسته می‌شوند. */
    if (comfortModeBound) {
      syncComfortControls();
      return;
    }
    comfortModeBound = true;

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
  var activeBoards = [];
  var themeListenerBound = false;
  var graphGeneration = 0;

  /* با تغییر تم، همه‌ی نمودارهای صفحه‌ی جاری رنگ می‌گیرند. این شنونده یک بار
     و برای همیشه بسته می‌شود؛ فهرست رندررها با هر جابه‌جایی صفحه خالی می‌شود. */
  function bindGraphThemeListener() {
    if (themeListenerBound) return;
    themeListenerBound = true;
    window.addEventListener("math:themechange", function () {
      for (var r = 0; r < activeGraphRenderers.length; r++) {
        try {
          activeGraphRenderers[r]();
        } catch (_) {}
      }
    });
  }

  /* آزادسازی تخته‌های JSXGraph صفحه‌ی قبلی (جلوگیری از نشتی حافظه) */
  function releaseGraphs() {
    for (var i = 0; i < activeBoards.length; i++) {
      var board = activeBoards[i];
      try {
        if (board && board._mathResizeObserver) {
          board._mathResizeObserver.disconnect();
          board._mathResizeObserver = null;
        }
        if (board && typeof JXG !== "undefined" && JXG.JSXGraph && JXG.JSXGraph.freeBoard) {
          JXG.JSXGraph.freeBoard(board);
        }
      } catch (_) {}
    }
    activeBoards = [];
    activeGraphRenderers = [];
    graphGeneration += 1;
  }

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
      board._mathResizeObserver = ro;
    }

    activeBoards.push(board);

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

  function initAbsoluteValueGraph(JXG, host) {
    var bounds = [
      Number(host.getAttribute("data-xmin") || -6),
      Number(host.getAttribute("data-ymax") || 7),
      Number(host.getAttribute("data-xmax") || 9),
      Number(host.getAttribute("data-ymin") || -2)
    ];
    var initCenter = Number(host.getAttribute("data-center") || 2);
    var initDistance = Number(host.getAttribute("data-distance") || 3);

    var ctx = createResponsiveBoard(JXG, host, bounds);
    var board = ctx.board;
    var palette = getGraphPalette();

    /* state.p بین ۰ تا ۳ است: ۰ یعنی فقط مرکز، ۱ یعنی شکل V کامل شده،
       ۲ یعنی خط افقی y=c هم رسم شده و ۳ یعنی خط‌های راهنما تا جواب‌ها پایین آمده‌اند. */
    var state = { center: initCenter, distance: initDistance, p: 3, speed: 1 };

    var stageTexts = [
      "اول مرکز را پیدا می‌کنیم: عبارت |x − h| وقتی صفر می‌شود که x = h باشد؛ پس نمودار از نقطه (h, 0) روی محور افقی شروع می‌شود.",
      "حالا قدر مطلق یک شکل V می‌سازد: هرچه x از مرکز دورتر شود، فاصله‌اش بیشتر و مقدار |x − h| بزرگ‌تر می‌شود.",
      "خط افقی y = c ارتفاع خواسته‌شده را نشان می‌دهد. جواب‌های |x − h| = c همان نقاطی هستند که این خط، منحنی V را قطع می‌کند.",
      "از نقاط تقاطع خط عمودی پایین می‌آییم: فاصله مرکز تا هر جواب دقیقاً برابر c است، پس دو جواب x = h − c و x = h + c داریم."
    ];

    function clamp01(v) {
      return Math.max(0, Math.min(1, v));
    }
    function grow(from) {
      return clamp01(state.p - from);
    }

    function dynPoint(xFn, yFn, opts) {
      return board.create(
        "point",
        [
          function () {
            return xFn();
          },
          function () {
            return yFn();
          }
        ],
        opts
      );
    }

    var centreGuideBottom = dynPoint(
      function () {
        return state.center;
      },
      function () {
        return bounds[3];
      },
      { visible: false, fixed: true, highlight: false }
    );
    var centreGuideTop = dynPoint(
      function () {
        return state.center;
      },
      function () {
        return bounds[1];
      },
      { visible: false, fixed: true, highlight: false }
    );
    var centreGuide = board.create("segment", [centreGuideBottom, centreGuideTop], {
      strokeColor: palette.guide,
      strokeWidth: 1.4,
      dash: 2,
      fixed: true,
      highlight: false,
      withLabel: false
    });

    var vertexPt = dynPoint(
      function () {
        return state.center;
      },
      function () {
        return 0;
      },
      { visible: false, fixed: true, highlight: false }
    );
    var leftFarPt = dynPoint(
      function () {
        return state.center - grow(0) * (state.center - bounds[0]);
      },
      function () {
        return grow(0) * (state.center - bounds[0]);
      },
      { visible: false, fixed: true, highlight: false }
    );
    var rightFarPt = dynPoint(
      function () {
        return state.center + grow(0) * (bounds[2] - state.center);
      },
      function () {
        return grow(0) * (bounds[2] - state.center);
      },
      { visible: false, fixed: true, highlight: false }
    );
    var vLeft = board.create("segment", [vertexPt, leftFarPt], {
      strokeColor: palette.curve,
      strokeWidth: 2.6,
      fixed: true,
      highlight: false,
      visible: function () {
        return state.p > 0.02;
      }
    });
    var vRight = board.create("segment", [vertexPt, rightFarPt], {
      strokeColor: palette.curve,
      strokeWidth: 2.6,
      fixed: true,
      highlight: false,
      visible: function () {
        return state.p > 0.02;
      }
    });

    var centrePt = dynPoint(
      function () {
        return state.center;
      },
      function () {
        return 0;
      },
      {
        name: "h",
        size: 4,
        strokeColor: palette.point,
        fillColor: palette.point,
        label: { strokeColor: palette.text, fontSize: 12, offset: [8, 8] },
        fixed: true,
        highlight: false
      }
    );

    var hLeftPt = dynPoint(
      function () {
        return state.center - grow(1) * (state.center - bounds[0]);
      },
      function () {
        return state.distance;
      },
      { visible: false, fixed: true, highlight: false }
    );
    var hRightPt = dynPoint(
      function () {
        return state.center + grow(1) * (bounds[2] - state.center);
      },
      function () {
        return state.distance;
      },
      { visible: false, fixed: true, highlight: false }
    );
    var hLine = board.create("segment", [hLeftPt, hRightPt], {
      strokeColor: palette.secondary,
      strokeWidth: 2.4,
      fixed: true,
      highlight: false,
      visible: function () {
        return state.p > 1.02;
      }
    });

    function guidePair(sign) {
      var top = dynPoint(
        function () {
          return state.center + sign * state.distance;
        },
        function () {
          return state.distance;
        },
        { visible: false, fixed: true, highlight: false }
      );
      var bottom = dynPoint(
        function () {
          return state.center + sign * state.distance;
        },
        function () {
          return state.distance * (1 - grow(2));
        },
        { visible: false, fixed: true, highlight: false }
      );
      var seg = board.create("segment", [top, bottom], {
        strokeColor: palette.guide,
        strokeWidth: 1.5,
        dash: 2,
        fixed: true,
        highlight: false,
        visible: function () {
          return state.p > 2.02;
        }
      });
      var inter = dynPoint(
        function () {
          return state.center + sign * state.distance;
        },
        function () {
          return state.distance;
        },
        {
          name: "",
          size: 3.5,
          strokeColor: palette.secondary,
          fillColor: palette.secondary,
          fixed: true,
          highlight: false,
          visible: function () {
            return state.p >= 1.98 && (sign > 0 ? state.distance > 0 : true);
          }
        }
      );
      var sol = dynPoint(
        function () {
          return state.center + sign * state.distance;
        },
        function () {
          return 0;
        },
        {
          name: "",
          size: 4,
          strokeColor: palette.point,
          fillColor: palette.point,
          fixed: true,
          highlight: false,
          visible: function () {
            return state.p >= 2.97 && (sign > 0 ? state.distance > 0 : true);
          }
        }
      );
      return { seg: seg, inter: inter, sol: sol };
    }
    var guideL = guidePair(-1);
    var guideR = guidePair(1);

    var ctrlStage = document.getElementById(host.id + "-ctrl-stage");
    var ctrlCenter = document.getElementById(host.id + "-ctrl-center");
    var ctrlDistance = document.getElementById(host.id + "-ctrl-distance");
    var valStage = document.getElementById(host.id + "-val-stage");
    var valCenter = document.getElementById(host.id + "-val-center");
    var valDistance = document.getElementById(host.id + "-val-distance");
    var outEq = document.getElementById(host.id + "-out-eq");
    var outCenter = document.getElementById(host.id + "-out-center");
    var outDistance = document.getElementById(host.id + "-out-distance");
    var outSolutions = document.getElementById(host.id + "-out-solutions");
    var stageText = document.getElementById(host.id + "-stage-text");
    var playBtn = document.getElementById(host.id + "-play");
    var prevBtn = document.getElementById(host.id + "-prev");
    var nextBtn = document.getElementById(host.id + "-next");
    var resetBtn = document.getElementById(host.id + "-reset");

    function stageIndex() {
      if (state.p <= 0.01) return 0;
      return Math.min(3, Math.ceil(state.p));
    }

    function formatEquation() {
      var c = state.center;
      var inside;
      if (c === 0) inside = "x";
      else if (c > 0) inside = "x - " + formatNum(c);
      else inside = "x + " + formatNum(Math.abs(c));
      return "|" + inside + "| = " + formatNum(state.distance);
    }

    function formatSolutions() {
      if (state.distance === 0) return "x = " + formatNum(state.center);
      return (
        "x = " +
        formatNum(state.center - state.distance) +
        " , x = " +
        formatNum(state.center + state.distance)
      );
    }

    function updateUI() {
      if (valCenter) valCenter.textContent = formatNum(state.center);
      if (valDistance) valDistance.textContent = formatNum(state.distance);
      if (valStage) valStage.textContent = formatNum(stageIndex());
      if (outEq) outEq.textContent = formatEquation();
      if (outCenter) outCenter.textContent = formatNum(state.center);
      if (outDistance) outDistance.textContent = formatNum(state.distance);
      if (outSolutions) outSolutions.textContent = formatSolutions();
      if (stageText) stageText.textContent = stageTexts[stageIndex()];
      if (ctrlStage && document.activeElement !== ctrlStage) {
        ctrlStage.value = String(state.p);
      }
      board.update();
    }

    function setProgress(p) {
      state.p = Math.max(0, Math.min(3, p));
      board.suspendUpdate();
      updateUI();
      board.unsuspendUpdate();
    }

    var rafId = null;
    var animFrom = 0;
    var animTo = 3;
    var animStart = 0;
    var animDuration = 3600;
    var playing = false;
    var visibilityObserver = null;

    function setPlayButton() {
      if (!playBtn) return;
      playBtn.textContent = playing ? "مکث" : "پخش انیمیشن";
      playBtn.setAttribute("aria-pressed", playing ? "true" : "false");
    }

    function stopAnimation() {
      if (rafId !== null) window.cancelAnimationFrame(rafId);
      rafId = null;
      playing = false;
      setPlayButton();
    }

    function easeInOut(t) {
      return t * t * (3 - 2 * t);
    }

    function tick(now) {
      rafId = null;
      if (!host.isConnected) {
        playing = false;
        if (visibilityObserver) visibilityObserver.disconnect();
        return;
      }
      var t = Math.min(1, (now - animStart) / Math.max(1, animDuration));
      setProgress(animFrom + (animTo - animFrom) * easeInOut(t));
      if (t < 1) {
        rafId = window.requestAnimationFrame(tick);
      } else {
        playing = false;
        setPlayButton();
      }
    }

    function animateTo(target, fullDuration) {
      if (prefersReducedMotion()) {
        stopAnimation();
        setProgress(target);
        return;
      }
      if (rafId !== null) window.cancelAnimationFrame(rafId);
      animFrom = state.p;
      animTo = target;
      var span = Math.abs(target - animFrom) / 3;
      animDuration = Math.max(160, (fullDuration * Math.max(span, 0.08)) / state.speed);
      animStart = window.performance.now();
      playing = true;
      setPlayButton();
      rafId = window.requestAnimationFrame(tick);
    }

    function onParamSlide() {
      stopAnimation();
      if (ctrlCenter) state.center = Number(ctrlCenter.value);
      if (ctrlDistance) state.distance = Number(ctrlDistance.value);
      board.suspendUpdate();
      updateUI();
      board.unsuspendUpdate();
    }

    if (ctrlCenter) ctrlCenter.addEventListener("input", onParamSlide);
    if (ctrlDistance) ctrlDistance.addEventListener("input", onParamSlide);

    if (ctrlStage) {
      ctrlStage.addEventListener("input", function () {
        stopAnimation();
        setProgress(Number(ctrlStage.value));
      });
    }

    if (playBtn) {
      playBtn.addEventListener("click", function () {
        if (playing) {
          stopAnimation();
          return;
        }
        if (state.p >= 2.999) setProgress(0);
        animateTo(3, 3600);
      });
    }

    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        var target = Number.isInteger(state.p) ? state.p - 1 : Math.floor(state.p);
        animateTo(Math.max(0, target), 1600);
      });
    }

    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        var target = Number.isInteger(state.p) ? state.p + 1 : Math.ceil(state.p);
        animateTo(Math.min(3, target), 1600);
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        stopAnimation();
        state.center = initCenter;
        state.distance = initDistance;
        if (ctrlCenter) ctrlCenter.value = String(initCenter);
        if (ctrlDistance) ctrlDistance.value = String(initDistance);
        setProgress(3);
      });
    }

    var scope = host.closest ? host.closest(".graph-figure") : null;
    var speedBtns = scope ? scope.querySelectorAll("[data-abs-speed]") : [];
    for (var i = 0; i < speedBtns.length; i++) {
      speedBtns[i].addEventListener("click", function (ev) {
        var btn = ev.currentTarget;
        state.speed = Number(btn.getAttribute("data-abs-speed")) || 1;
        for (var j = 0; j < speedBtns.length; j++) {
          speedBtns[j].setAttribute(
            "aria-pressed",
            speedBtns[j] === btn ? "true" : "false"
          );
        }
      });
    }

    if (typeof IntersectionObserver === "function") {
      visibilityObserver = new IntersectionObserver(
        function (entries) {
          if (entries.length && !entries[0].isIntersecting && playing) {
            stopAnimation();
          }
        },
        { threshold: 0.05 }
      );
      visibilityObserver.observe(host);
    }

    activeGraphRenderers.push(function () {
      var p = ctx.applyTheme();
      centreGuide.setAttribute({ strokeColor: p.guide });
      vLeft.setAttribute({ strokeColor: p.curve });
      vRight.setAttribute({ strokeColor: p.curve });
      centrePt.setAttribute({
        strokeColor: p.point,
        fillColor: p.point,
        label: { strokeColor: p.text }
      });
      hLine.setAttribute({ strokeColor: p.secondary });
      guideL.seg.setAttribute({ strokeColor: p.guide });
      guideR.seg.setAttribute({ strokeColor: p.guide });
      guideL.inter.setAttribute({ strokeColor: p.secondary, fillColor: p.secondary });
      guideR.inter.setAttribute({ strokeColor: p.secondary, fillColor: p.secondary });
      guideL.sol.setAttribute({ strokeColor: p.point, fillColor: p.point });
      guideR.sol.setAttribute({ strokeColor: p.point, fillColor: p.point });
      board.update();
    });

    setPlayButton();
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

    var generation = graphGeneration;

    loadJsxGraphAssets()
      .then(function (JXG) {
        /* اگر کاربر پیش از پایان بارگذاری صفحه را عوض کرده باشد، کاری نکن */
        if (generation !== graphGeneration) return;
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
          } else if (graphType === "absolute-value-equation") {
            initAbsoluteValueGraph(JXG, host);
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

        bindGraphThemeListener();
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
     ۶. چرخه‌ی عمر صفحه و ناوبری بدون رفرش (SPA)
     ------------------------------------------------------------------------ */

  var pageCleanups = [];
  var routeCache = {};
  var routeCacheKeys = [];
  var navigateSeq = 0;
  var routerBound = false;

  function prefersReducedMotion() {
    if (document.documentElement.getAttribute("data-reduce-motion") === "true") {
      return true;
    }
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  /* نوار بارگذاری بالای صفحه */
  var progressEl = null;
  var progressTimer = null;

  function ensureProgressBar() {
    if (progressEl && progressEl.parentNode) return progressEl;
    progressEl = document.createElement("div");
    progressEl.className = "route-progress";
    progressEl.setAttribute("aria-hidden", "true");
    progressEl.innerHTML = '<span class="route-progress__bar"></span>';
    document.body.appendChild(progressEl);
    return progressEl;
  }

  function startProgress() {
    var el = ensureProgressBar();
    if (progressTimer) {
      window.clearTimeout(progressTimer);
      progressTimer = null;
    }
    el.classList.remove("is-done");
    /* اجازه بده مرورگر پیش از افزودن کلاس، چیدمان را ثبت کند */
    void el.offsetWidth;
    el.classList.add("is-active");
  }

  function finishProgress() {
    if (!progressEl) return;
    progressEl.classList.add("is-done");
    progressEl.classList.remove("is-active");
    progressTimer = window.setTimeout(function () {
      if (progressEl) progressEl.classList.remove("is-done");
      progressTimer = null;
    }, 460);
  }

  /* پاک‌سازی صفحه‌ی جاری: نمودارها آزاد، ویدیوها متوقف، شنونده‌های اختصاصی حذف */
  function runPageCleanups() {
    releaseGraphs();

    var videos = document.querySelectorAll("main video");
    for (var v = 0; v < videos.length; v++) {
      try {
        videos[v].pause();
        videos[v].removeAttribute("src");
        var sources = videos[v].querySelectorAll("source");
        for (var k = 0; k < sources.length; k++) sources[k].removeAttribute("src");
        videos[v].load();
      } catch (_) {}
    }

    var list = pageCleanups.slice();
    pageCleanups = [];
    for (var i = list.length - 1; i >= 0; i--) {
      try {
        list[i]();
      } catch (_) {}
    }
  }

  function onPageCleanup(fn) {
    if (typeof fn === "function") pageCleanups.push(fn);
  }

  /* راه‌اندازی محتوای صفحه (برای بارگذاری اول و برای هر جابه‌جایی) */
  function initPageContent() {
    renderMathIn(document);
    initLessonModules();
    initCatalogPage();
    initMathGraphs();
    initMediaPlayers();
    initHero();
  }

  function isHtmlPageUrl(url) {
    if (!url || url.origin !== window.location.origin) return false;
    if (url.protocol !== "http:" && url.protocol !== "https:") return false;
    /* فقط صفحه‌های HTML واقعی: با .html یا با / پایانی */
    return /\.html?$/i.test(url.pathname) || /\/$/.test(url.pathname);
  }

  /* آدرسی که ارزش ناوبری بدون رفرش دارد، وگرنه null */
  function getNavigableUrl(anchor) {
    if (!anchor || anchor.getAttribute("data-spa") === "off") return null;
    if (anchor.target && anchor.target !== "_self") return null;
    if (anchor.hasAttribute("download")) return null;
    var rel = anchor.getAttribute("rel") || "";
    if (rel && rel.indexOf("external") !== -1) return null;

    var href = anchor.getAttribute("href");
    if (!href || /^(mailto:|tel:|javascript:)/i.test(href)) return null;

    var url;
    try {
      url = new URL(href, window.location.href);
    } catch (_) {
      return null;
    }
    if (!isHtmlPageUrl(url)) return null;

    var here = new URL(window.location.href);
    if (url.pathname === here.pathname && url.search === here.search) return null;

    return url;
  }

  function fetchPage(url) {
    var key = url.href;
    if (Object.prototype.hasOwnProperty.call(routeCache, key)) {
      return Promise.resolve(routeCache[key]);
    }
    return fetch(key, {
      credentials: "same-origin",
      headers: { Accept: "text/html" }
    })
      .then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        var type = res.headers.get("content-type") || "";
        if (type && type.indexOf("text/html") === -1) {
          throw new Error("not html");
        }
        return res.text();
      })
      .then(function (html) {
        routeCache[key] = html;
        routeCacheKeys.push(key);
        while (routeCacheKeys.length > 6) {
          var oldest = routeCacheKeys.shift();
          delete routeCache[oldest];
        }
        return html;
      });
  }

  var pendingScroll = null;

  /* اسکرول مقصد؛ هم بلافاصله و هم پس از پایان View Transition اجرا می‌شود */
  function applyPendingScroll() {
    if (!pendingScroll) return;
    var htmlStyle = document.documentElement.style;
    var previousBehavior = htmlStyle.scrollBehavior;
    /* CSS می‌گوید scroll-behavior: smooth؛ برای پرش فوری، موقتاً خاموشش می‌کنیم */
    htmlStyle.scrollBehavior = "auto";
    if (pendingScroll.elementId) {
      var el = document.getElementById(pendingScroll.elementId);
      if (el) el.scrollIntoView({ block: "start", behavior: "auto" });
      else window.scrollTo(0, 0);
    } else if (typeof pendingScroll.scrollY === "number") {
      window.scrollTo(0, pendingScroll.scrollY);
    } else {
      window.scrollTo(0, 0);
    }
    /* مستقیم روی عنصر اسکرول‌شونده هم صفر می‌کنیم؛ بعضی مرورگرها پس از
       View Transition موقعیت قبلی را برمی‌گردانند. */
    var scroller = document.scrollingElement || document.documentElement;
    if (scroller && !pendingScroll.elementId) {
      scroller.scrollTop = typeof pendingScroll.scrollY === "number" ? pendingScroll.scrollY : 0;
      scroller.scrollLeft = 0;
    }
    htmlStyle.scrollBehavior = previousBehavior;

    if (!pendingScroll.repeated) {
      pendingScroll.repeated = true;
      window.requestAnimationFrame(function () {
        window.setTimeout(applyPendingScroll, 0);
      });
    }
  }

  function collectBodyData(bodyEl) {
    var data = {};
    if (!bodyEl) return data;
    for (var i = 0; i < bodyEl.attributes.length; i++) {
      var attr = bodyEl.attributes[i];
      if (attr.name.indexOf("data-") === 0) {
        data[attr.name] = attr.value;
      }
    }
    return data;
  }

  function parsePageDocument(html) {
    var doc = new DOMParser().parseFromString(html, "text/html");
    var main = doc.querySelector("main");
    if (!main) return null;
    var titleEl = doc.querySelector("title");
    var descEl = doc.querySelector('meta[name="description"]');
    return {
      main: main,
      title: titleEl ? titleEl.textContent : document.title,
      description: descEl ? descEl.getAttribute("content") : "",
      root: doc.documentElement.getAttribute("data-root") || "./",
      bodyClass: doc.body ? doc.body.getAttribute("class") || "" : "",
      bodyData: collectBodyData(doc.body)
    };
  }

  /* جابه‌جایی همگام DOM؛ عمداً بدون await تا با View Transitions سازگار بماند */
  function applyPage(page, url, opts) {
    var oldMain = document.querySelector("main");
    if (!oldMain) {
      window.location.assign(url.href);
      return;
    }

    runPageCleanups();

    document.title = page.title;
    var meta = document.querySelector('meta[name="description"]');
    if (meta && page.description) meta.setAttribute("content", page.description);

    /* پیشوند ریپو (مثل /math-teach-skill/) از خود صفحه‌ی مقصد می‌آید */
    document.documentElement.setAttribute("data-root", page.root);

    var body = document.body;
    var names = [];
    for (var i = 0; i < body.attributes.length; i++) {
      var name = body.attributes[i].name;
      if (name === "class" || name.indexOf("data-") === 0) names.push(name);
    }
    for (var j = 0; j < names.length; j++) body.removeAttribute(names[j]);
    if (page.bodyClass) body.setAttribute("class", page.bodyClass);
    for (var key in page.bodyData) {
      if (Object.prototype.hasOwnProperty.call(page.bodyData, key)) {
        body.setAttribute(key, page.bodyData[key]);
      }
    }

    var newMain = document.importNode(page.main, true);
    oldMain.parentNode.replaceChild(newMain, oldMain);

    initPageContent();

    var target = null;
    if (url.hash) {
      var id = url.hash.slice(1);
      try {
        id = decodeURIComponent(id);
      } catch (_) {}
      target = id ? document.getElementById(id) : null;
    }

    pendingScroll = {
      elementId: target ? target.id : null,
      scrollY: typeof opts.scrollY === "number" ? opts.scrollY : null
    };
    applyPendingScroll();

    /* انتقال فوکوس به تیتر صفحه‌ی تازه برای صفحه‌خوان و کاربر کیبورد */
    var focusTarget = newMain.querySelector("h1") || newMain;
    if (focusTarget) {
      if (!focusTarget.hasAttribute("tabindex")) {
        focusTarget.setAttribute("tabindex", "-1");
      }
      try {
        focusTarget.focus({ preventScroll: true });
      } catch (_) {
        focusTarget.focus();
      }
    }
  }

  function navigateTo(url, opts) {
    opts = opts || {};
    var seq = ++navigateSeq;
    startProgress();

    return fetchPage(url)
      .then(function (html) {
        if (seq !== navigateSeq) return;
        var page = parsePageDocument(html);
        if (!page) throw new Error("main not found");

        var commit = function () {
          /* اول آدرس، بعد تعویض محتوا: مسیرهای نسبی (مثل vendor/) باید نسبت به
             آدرس صفحه‌ی مقصد حل شوند، نه صفحه‌ی قبلی. */
          if (!opts.skipHistory) {
            var state = { spa: true, scrollY: 0, seq: seq };
            if (opts.replace) history.replaceState(state, "", url.href);
            else history.pushState(state, "", url.href);
          }
          applyPage(page, url, opts);
        };

        if (document.startViewTransition && !prefersReducedMotion() && !opts.skipTransition) {
          var transition = document.startViewTransition(commit);
          var done = transition.finished || transition.updateCallbackDone;
          if (done && typeof done.then === "function") {
            return done.then(
              function () {
                applyPendingScroll();
              },
              function () {
                applyPendingScroll();
              }
            );
          }
          return undefined;
        }
        commit();
        return undefined;
      })
      .catch(function () {
        if (seq !== navigateSeq) return;
        /* شکست fetch: لینک مثل یک لینک معمولی باز می‌شود */
        routeCache = {};
        routeCacheKeys = [];
        window.location.assign(url.href);
      })
      .then(function () {
        if (seq === navigateSeq) {
          finishProgress();
          /* دوباره‌کاری بی‌ضرر: بعضی مرورگرها اسکرول را بعد از انتقال برمی‌گردانند */
          applyPendingScroll();
        }
      });
  }

  function rememberScroll() {
    if (!window.history || !history.replaceState) return;
    try {
      history.replaceState(
        { spa: true, scrollY: window.scrollY || 0, url: window.location.href },
        "",
        window.location.href
      );
    } catch (_) {}
  }

  function onDocumentClick(ev) {
    if (ev.defaultPrevented || ev.button !== 0) return;
    if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
    var node = ev.target;
    var anchor = node && node.closest ? node.closest("a[href]") : null;
    if (!anchor) return;
    var url = getNavigableUrl(anchor);
    if (!url) return;
    ev.preventDefault();
    rememberScroll();
    navigateTo(url, {});
  }

  function onPopState(ev) {
    var url = new URL(window.location.href);
    if (!isHtmlPageUrl(url)) {
      window.location.reload();
      return;
    }
    var state = ev.state || {};
    navigateTo(url, {
      skipHistory: true,
      skipTransition: true,
      scrollY: typeof state.scrollY === "number" ? state.scrollY : 0
    });
  }

  function onPointerOver(ev) {
    var node = ev.target;
    var anchor = node && node.closest ? node.closest("a[href]") : null;
    if (!anchor) return;
    var url = getNavigableUrl(anchor);
    if (!url) return;
    if (Object.prototype.hasOwnProperty.call(routeCache, url.href)) return;
    fetchPage(url).catch(function () {});
  }

  function initRouter() {
    if (routerBound) return;
    routerBound = true;

    document.addEventListener("click", onDocumentClick);
    window.addEventListener("popstate", onPopState);
    document.addEventListener("mouseover", onPointerOver);
    document.addEventListener("focusin", onPointerOver);

    /* صفحه‌ی اول هم باید state داشته باشد تا برگشت به آن اسکرول درست بدهد */
    try {
      history.replaceState(
        { spa: true, scrollY: window.scrollY || 0, url: window.location.href },
        "",
        window.location.href
      );
    } catch (_) {}
  }

  /* ------------------------------------------------------------------------
     ۷. پخش‌کننده‌ی ویدیو (صفحه‌ی اصلی و درس‌ها)
     ------------------------------------------------------------------------ */

  var VIDEO_PROGRESS_KEY = "math-teach-video-progress-v1";

  var PLAYER_ICONS = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z" fill="currentColor" stroke="none"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5h3v14H8zm5 0h3v14h-3z" fill="currentColor" stroke="none"/></svg>',
    back: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M11 5 4 12l7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 5l-7 7 7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    fwd: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M4 5l7 7-7 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    volume: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h3l5-4v14l-5-4H4z" fill="currentColor" stroke="none"/><path d="M16 8.5a5 5 0 0 1 0 7" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    muted: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h3l5-4v14l-5-4H4z" fill="currentColor" stroke="none"/><path d="M16 9l5 6m0-6-5 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    subs: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="3" fill="none" stroke="currentColor" stroke-width="2"/><path d="M7 14h4m3 0h3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
    pip: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="3" fill="none" stroke="currentColor" stroke-width="2"/><rect x="12" y="12" width="7" height="5" rx="1.5" fill="currentColor"/></svg>',
    full: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 15v5h-5M15 4h5v5M9 20H4v-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    download: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v10m0 0 4-4m-4 4-4-4" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><path d="M5 19h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>'
  };

  function readVideoStart(src) {
    try {
      var raw = window.localStorage.getItem(VIDEO_PROGRESS_KEY);
      var map = raw ? JSON.parse(raw) : {};
      var value = Number(map[src] || 0);
      return isFinite(value) && value > 0 ? value : 0;
    } catch (_) {
      return 0;
    }
  }

  function writeVideoProgress(src, time) {
    if (!src) return;
    try {
      var raw = window.localStorage.getItem(VIDEO_PROGRESS_KEY);
      var map = raw ? JSON.parse(raw) : {};
      map[src] = Math.round(time * 10) / 10;
      window.localStorage.setItem(VIDEO_PROGRESS_KEY, JSON.stringify(map));
    } catch (_) {}
  }

  function formatClock(seconds) {
    if (!isFinite(seconds) || seconds < 0) seconds = 0;
    var total = Math.floor(seconds);
    var m = Math.floor(total / 60);
    var s = total % 60;
    return toFaDigits(m) + ":" + (s < 10 ? "۰" + toFaDigits(s) : toFaDigits(s));
  }

  function setupPlayer(host) {
    if (!host || host.getAttribute("data-player-ready") === "true") return;
    var video = host.querySelector("video");
    if (!video) return;
    host.setAttribute("data-player-ready", "true");

    var mp4Source = video.querySelector('source[type="video/mp4"]');
    var downloadHref = mp4Source
      ? mp4Source.getAttribute("src") || mp4Source.getAttribute("data-src") || ""
      : "";
    var subsTrack = video.querySelector('track[kind="subtitles"]');
    var reduceMotion = prefersReducedMotion();
    var manifestUrl = video.getAttribute("data-manifest");

    /* منبع‌ها فقط وقتی به ویدیو چسبانده می‌شوند که فایل واقعاً منتشر شده باشد؛
       این‌طور تا زمان انتشار، مرورگر هیچ درخواست ۴۰۴ نمی‌فرستد و کاور می‌ماند. */
    function attachMediaSources() {
      var lazySources = video.querySelectorAll("source[data-src]");
      for (var i = 0; i < lazySources.length; i++) {
        lazySources[i].setAttribute("src", lazySources[i].getAttribute("data-src"));
      }
      var lazyTracks = video.querySelectorAll("track[data-src]");
      for (var j = 0; j < lazyTracks.length; j++) {
        lazyTracks[j].setAttribute("src", lazyTracks[j].getAttribute("data-src"));
      }
      try {
        video.load();
      } catch (_) {}
    }

    var wrapper = document.createElement("div");
    wrapper.className = "player";
    wrapper.innerHTML =
      '<div class="player__stage">' +
      '<button type="button" class="player__bigplay" data-act="toggle" aria-label="پخش ویدیو">' +
      PLAYER_ICONS.play +
      "</button>" +
      '<p class="player__note" hidden></p>' +
      "</div>" +
      '<div class="player__bar">' +
      '<button type="button" class="player__btn" data-act="toggle" aria-label="پخش">' +
      PLAYER_ICONS.play +
      "</button>" +
      '<button type="button" class="player__btn" data-act="back" aria-label="۱۰ ثانیه عقب">' +
      PLAYER_ICONS.back +
      "</button>" +
      '<button type="button" class="player__btn" data-act="fwd" aria-label="۱۰ ثانیه جلو">' +
      PLAYER_ICONS.fwd +
      "</button>" +
      '<div class="player__seek-wrap">' +
      '<input type="range" class="player__seek" min="0" max="1000" value="0" step="1" aria-label="نوار زمان ویدیو">' +
      '<span class="player__time"><span data-time-current>۰:۰۰</span> / <span data-time-total>۰:۰۰</span></span>' +
      "</div>" +
      '<button type="button" class="player__btn" data-act="mute" aria-label="صدا" aria-pressed="false">' +
      PLAYER_ICONS.volume +
      "</button>" +
      '<input type="range" class="player__volume" min="0" max="100" value="100" step="1" aria-label="میزان صدا">' +
      '<button type="button" class="player__btn" data-act="subs" aria-label="زیرنویس" aria-pressed="false" hidden>' +
      PLAYER_ICONS.subs +
      "</button>" +
      '<button type="button" class="player__btn player__btn--speed" data-act="speed" aria-label="سرعت پخش">۱×</button>' +
      '<button type="button" class="player__btn" data-act="pip" aria-label="تصویر در تصویر" hidden>' +
      PLAYER_ICONS.pip +
      "</button>" +
      '<button type="button" class="player__btn" data-act="full" aria-label="تمام‌صفحه">' +
      PLAYER_ICONS.full +
      "</button>" +
      (downloadHref
        ? '<a class="player__btn" href="' + downloadHref + '" download aria-label="دانلود ویدیو">' + PLAYER_ICONS.download + "</a>"
        : "") +
      "</div>";

    var stage = wrapper.querySelector(".player__stage");
    stage.insertBefore(video, stage.firstChild);
    host.appendChild(wrapper);

    video.classList.add("player__video");

    var bigPlay = wrapper.querySelector(".player__bigplay");
    var toggleBtns = wrapper.querySelectorAll('[data-act="toggle"]');
    var seek = wrapper.querySelector(".player__seek");
    var timeCurrent = wrapper.querySelector("[data-time-current]");
    var timeTotal = wrapper.querySelector("[data-time-total]");
    var muteBtn = wrapper.querySelector('[data-act="mute"]');
    var volume = wrapper.querySelector(".player__volume");
    var subsBtn = wrapper.querySelector('[data-act="subs"]');
    var speedBtn = wrapper.querySelector('[data-act="speed"]');
    var pipBtn = wrapper.querySelector('[data-act="pip"]');
    var fullBtn = wrapper.querySelector('[data-act="full"]');
    var note = wrapper.querySelector(".player__note");

    var speeds = [1, 1.25, 1.5, 0.75, 2];
    var speedIndex = 0;
    var subsOn = false;
    var startAt = video.loop ? 0 : readVideoStart(downloadHref || video.currentSrc);
    var resumed = false;

    if (subsTrack) {
      subsBtn.hidden = false;
      subsTrack.mode = "hidden";
    } else {
      subsBtn.hidden = true;
    }

    if (document.pictureInPictureEnabled && typeof video.requestPictureInPicture === "function") {
      pipBtn.hidden = false;
    }

    /* کاور تا وقتی ویدیو واقعاً موجود است */
    function markUnavailable() {
      host.classList.add("is-unavailable");
      wrapper.classList.add("is-unavailable");
      note.hidden = false;
      note.textContent = "ویدیوی معرفی هنوز منتشر نشده است؛ به‌زودی همین‌جا پخش می‌شود.";
      bigPlay.hidden = true;
    }

    function markAvailable() {
      host.classList.remove("is-unavailable");
      wrapper.classList.remove("is-unavailable");
      note.hidden = true;
    }

    video.addEventListener("loadedmetadata", function () {
      markAvailable();
      timeTotal.textContent = formatClock(video.duration);
      if (startAt > 2 && startAt < video.duration - 2) {
        video.currentTime = startAt;
        resumed = true;
      }
    });

    video.addEventListener("error", function () {
      if (video.error) markUnavailable();
    });

    var sources = video.querySelectorAll("source");
    for (var s = 0; s < sources.length; s++) {
      sources[s].addEventListener("error", function () {
        if (video.networkState === 3) markUnavailable();
      });
    }

    function syncPlayState() {
      var paused = video.paused;
      for (var i = 0; i < toggleBtns.length; i++) {
        toggleBtns[i].innerHTML = paused ? PLAYER_ICONS.play : PLAYER_ICONS.pause;
        toggleBtns[i].setAttribute("aria-label", paused ? "پخش" : "مکث");
      }
      bigPlay.hidden = !paused || host.classList.contains("is-unavailable");
    }

    function toggle() {
      if (video.paused) {
        var p = video.play();
        if (p && typeof p.catch === "function") p.catch(function () {});
      } else {
        video.pause();
      }
    }

    for (var t = 0; t < toggleBtns.length; t++) {
      toggleBtns[t].addEventListener("click", toggle);
    }

    wrapper.querySelector('[data-act="back"]').addEventListener("click", function () {
      video.currentTime = Math.max(0, video.currentTime - 10);
    });

    wrapper.querySelector('[data-act="fwd"]').addEventListener("click", function () {
      if (!isFinite(video.duration)) return;
      video.currentTime = Math.min(video.duration - 0.1, video.currentTime + 10);
    });

    seek.addEventListener("input", function () {
      if (!isFinite(video.duration)) return;
      video.currentTime = (Number(seek.value) / 1000) * video.duration;
    });

    video.addEventListener("timeupdate", function () {
      if (isFinite(video.duration) && video.duration > 0) {
        seek.value = String(Math.round((video.currentTime / video.duration) * 1000));
        timeCurrent.textContent = formatClock(video.currentTime);
      }
    });

    video.addEventListener("play", syncPlayState);
    video.addEventListener("pause", function () {
      syncPlayState();
      if (!video.loop) writeVideoProgress(downloadHref || video.currentSrc, video.currentTime);
    });
    video.addEventListener("ended", function () {
      host.classList.remove("is-playing");
      syncPlayState();
      if (!video.loop) writeVideoProgress(downloadHref || video.currentSrc, video.currentTime);
    });

    video.addEventListener("click", toggle);
    video.addEventListener("dblclick", function () {
      toggleFull();
    });

    function syncVolume() {
      var muted = video.muted || video.volume === 0;
      muteBtn.innerHTML = muted ? PLAYER_ICONS.muted : PLAYER_ICONS.volume;
      muteBtn.setAttribute("aria-pressed", muted ? "true" : "false");
      muteBtn.setAttribute("aria-label", muted ? "باصدا کردن" : "بی‌صدا کردن");
      volume.value = String(Math.round((video.muted ? 0 : video.volume) * 100));
    }

    muteBtn.addEventListener("click", function () {
      video.muted = !video.muted;
      if (!video.muted && video.volume === 0) video.volume = 0.8;
      syncVolume();
    });

    volume.addEventListener("input", function () {
      var value = Number(volume.value) / 100;
      video.volume = value;
      video.muted = value === 0;
      syncVolume();
    });

    video.addEventListener("volumechange", syncVolume);

    if (subsTrack) {
      subsBtn.addEventListener("click", function () {
        subsOn = !subsOn;
        subsTrack.mode = subsOn ? "showing" : "hidden";
        subsBtn.setAttribute("aria-pressed", subsOn ? "true" : "false");
        subsBtn.classList.toggle("is-active", subsOn);
        if (subsOn && video.paused && !video.loop) {
          /* زیرنویس فقط وقتی متن روی تصویر دیده می‌شود که پخش جریان داشته باشد */
          var p = video.play();
          if (p && typeof p.catch === "function") p.catch(function () {});
        }
      });
    }

    var speedLabels = ["۱×", "۱٫۲۵×", "۱٫۵×", "۰٫۷۵×", "۲×"];
    speedBtn.addEventListener("click", function () {
      speedIndex = (speedIndex + 1) % speeds.length;
      video.playbackRate = speeds[speedIndex];
      speedBtn.textContent = speedLabels[speedIndex];
      speedBtn.setAttribute("aria-label", "سرعت پخش: " + speedLabels[speedIndex]);
    });

    if (!pipBtn.hidden) {
      pipBtn.addEventListener("click", function () {
        if (document.pictureInPictureElement) {
          document.exitPictureInPicture().catch(function () {});
        } else {
          video.requestPictureInPicture().catch(function () {});
        }
      });
    }

    function toggleFull() {
      if (document.fullscreenElement) {
        document.exitFullscreen().catch(function () {});
        return;
      }
      if (typeof wrapper.requestFullscreen === "function") {
        wrapper.requestFullscreen().catch(function () {});
      } else if (typeof video.webkitEnterFullscreen === "function") {
        video.webkitEnterFullscreen();
      }
    }

    fullBtn.addEventListener("click", toggleFull);

    function tryAutoplay() {
      if (reduceMotion) return;
      var playing = video.play();
      if (playing && typeof playing.catch === "function") {
        playing.catch(function () {
          /* مرورگر پخش خودکار را نپذیرفت؛ کاور با دکمه‌ی پخش می‌ماند */
          bigPlay.hidden = false;
        });
      }
    }

    /* حالت کاهش حرکت: فقط کاور */
    if (reduceMotion) {
      video.removeAttribute("autoplay");
      video.autoplay = false;
      video.pause();
      host.classList.add("is-reduced");
    }

    if (manifestUrl) {
      fetch(manifestUrl, { credentials: "same-origin" })
        .then(function (res) {
          if (!res.ok) throw new Error("manifest");
          return res.json();
        })
        .then(function (manifest) {
          var entry = (manifest && manifest.intro) || null;
          if (!entry || !entry.available) {
            markUnavailable();
            return;
          }
          if (entry.poster) video.setAttribute("poster", entry.poster);
          attachMediaSources();
          tryAutoplay();
        })
        .catch(function () {
          markUnavailable();
        });
    } else {
      tryAutoplay();
    }

    if (resumed) {
      note.hidden = false;
      note.textContent = "از آخرین نقطه‌ای که دیده بودید ادامه یافت.";
      window.setTimeout(function () {
        if (!host.classList.contains("is-unavailable")) note.hidden = true;
      }, 4000);
    }

    /* توقف پخش وقتی ویدیو از دید خارج می‌شود (صرفه‌جویی باتری و تمرکز) */
    if (typeof IntersectionObserver === "function" && !video.loop) {
      var io = new IntersectionObserver(function (entries) {
        for (var i = 0; i < entries.length; i++) {
          if (!entries[i].isIntersecting && !video.paused) video.pause();
        }
      }, { threshold: 0.15 });
      io.observe(wrapper);
      onPageCleanup(function () {
        io.disconnect();
      });
    }

    syncPlayState();
    syncVolume();
  }

  /* ------------------------------------------------------------------------
     هیروی ویدیویی صفحه‌ی اصلی
     ویدیو بی‌صدا و بی‌وقفه پخش می‌شود؛ تنها دو دکمه (پخش/توقف و صدا) هست تا
     هیرو بوی پخش‌کننده‌ی رسانه ندهد. دکمه‌ی صدا نسخه‌ی گویندگی‌دار را می‌آورد و
     زیرنویس فارسی همان‌جا خوانده می‌شود. با «کاهش حرکت» فقط کاور می‌ماند.
     ------------------------------------------------------------------------ */

  var HERO_ICONS = {
    pause:
      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="9" y1="5" x2="9" y2="19"></line><line x1="15" y1="5" x2="15" y2="19"></line></svg>',
    play:
      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7.5 4.5l12 7.5-12 7.5z"></path></svg>',
    soundOn:
      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9.5h3L12 5v14l-5-4.5H4z"></path><path d="M16 8.5a5 5 0 0 1 0 7"></path><path d="M18.5 6a8.5 8.5 0 0 1 0 12"></path></svg>',
    soundOff:
      '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9.5h3L12 5v14l-5-4.5H4z"></path><line x1="16" y1="9.5" x2="21" y2="14.5"></line><line x1="21" y1="9.5" x2="16" y2="14.5"></line></svg>'
  };

  function initHero() {
    var hero = document.querySelector("[data-hero]");
    if (!hero) return;
    var video = hero.querySelector("[data-hero-video]");
    if (!video) return;
    if (hero.getAttribute("data-hero-ready") === "true") return;
    hero.setAttribute("data-hero-ready", "true");

    var toggleBtn = hero.querySelector("[data-hero-toggle]");
    var soundBtn = hero.querySelector("[data-hero-sound]");
    var captionEl = hero.querySelector("[data-hero-caption]");
    var trackEl = video.querySelector('track[kind="subtitles"]');
    var audioSrc = video.getAttribute("data-audio-src") || "";
    var usingAudio = false;

    function showStatic() {
      hero.classList.add("hero--static");
      try {
        video.pause();
        video.preload = "none";
      } catch (_) {}
    }

    if (prefersReducedMotion()) {
      showStatic();
      return;
    }

    video.muted = true;

    function syncToggle() {
      if (!toggleBtn) return;
      var paused = video.paused;
      toggleBtn.innerHTML = paused ? HERO_ICONS.play : HERO_ICONS.pause;
      toggleBtn.setAttribute("aria-label", paused ? "پخش ویدیو" : "توقف ویدیو");
      toggleBtn.setAttribute("aria-pressed", paused ? "true" : "false");
    }

    function syncSound() {
      if (!soundBtn) return;
      var on = usingAudio && !video.muted;
      soundBtn.innerHTML = on ? HERO_ICONS.soundOn : HERO_ICONS.soundOff;
      soundBtn.setAttribute("aria-pressed", on ? "true" : "false");
      soundBtn.setAttribute("aria-label", on ? "قطع صدا" : "پخش ویدیو با صدا و گویندگی فارسی");
      if (!on && captionEl) captionEl.hidden = true;
    }

    function playHero() {
      var attempt = video.play();
      if (attempt && typeof attempt.catch === "function") {
        attempt.catch(function () {
          /* مرورگر پخش خودکار را نگه داشته است؛ کاور می‌ماند و دکمه پخش ظاهر می‌شود */
          syncToggle();
        });
      }
    }

    /* خواندن زیرنویس فارسی از فایل VTT و نمایشش زیر متن هیرو */
    function bindCues() {
      if (!trackEl || !captionEl) return;
      try {
        trackEl.track.mode = "hidden";
      } catch (_) {
        return;
      }
      trackEl.track.addEventListener("cuechange", function () {
        var cues = trackEl.track.activeCues;
        var text = cues && cues.length ? String(cues[0].text || "").replace(/\s+/g, " ").trim() : "";
        if (!text || video.muted) {
          captionEl.hidden = true;
          captionEl.textContent = "";
          return;
        }
        captionEl.textContent = text;
        captionEl.hidden = false;
      });
    }

    if (toggleBtn) {
      toggleBtn.addEventListener("click", function () {
        hero.classList.remove("hero--static");
        if (video.paused) {
          playHero();
        } else {
          video.pause();
        }
      });
      video.addEventListener("play", syncToggle);
      video.addEventListener("pause", syncToggle);
    }

    if (soundBtn) {
      soundBtn.addEventListener("click", function () {
        /* بار اول: نسخه‌ی گویندگی‌دار جای لوپ بی‌صدا را می‌گیرد، از همان لحظه */
        if (!usingAudio && audioSrc) {
          var at = video.currentTime || 0;
          usingAudio = true;
          video.muted = false;
          video.setAttribute("src", audioSrc);
          try {
            video.load();
          } catch (_) {}
          video.addEventListener(
            "loadedmetadata",
            function onMeta() {
              video.removeEventListener("loadedmetadata", onMeta);
              try {
                video.currentTime = at;
              } catch (_) {}
              bindCues();
              playHero();
            },
            { once: true }
          );
          if (!video.paused) playHero();
        } else {
          video.muted = !video.muted;
          if (!video.muted && video.paused) playHero();
        }
        syncSound();
      });
    }

    video.addEventListener("error", showStatic);
    video.addEventListener("loadeddata", function () {
      hero.classList.remove("hero--static");
      syncToggle();
    });

    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(
        function (entries) {
          for (var i = 0; i < entries.length; i++) {
            if (entries[i].isIntersecting) {
              if (video.paused === false) continue;
              if (!hero.classList.contains("hero--static")) playHero();
            } else if (!video.paused) {
              video.pause();
            }
          }
        },
        { threshold: 0.12 }
      );
      io.observe(hero);
      onPageCleanup(function () {
        io.disconnect();
      });
    }

    onPageCleanup(function () {
      try {
        video.pause();
      } catch (_) {}
    });

    syncToggle();
    syncSound();
    playHero();
  }

  function initMediaPlayers() {
    var hosts = document.querySelectorAll("[data-video-player]");
    for (var i = 0; i < hosts.length; i++) {
      setupPlayer(hosts[i]);
    }
  }

  /* ------------------------------------------------------------------------
     ۸. راه‌اندازی مشترک
     ------------------------------------------------------------------------ */

  function boot() {
    initComfortMode();
    initPageContent();
    initRouter();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
