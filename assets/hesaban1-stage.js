/* موتور مشترک انیمیشن درس‌های «سؤال‌های نهایی حسابان ۱».
   هر درس فقط صحنهٔ خودش را می‌سازد؛ پخش/مکث، قبلی/بعدی، سرعت، اسلایدر و
   شمارندهٔ مرحله‌ها این‌جا یک‌بار نوشته شده‌اند تا همهٔ درس‌ها یک رفتار داشته باشند. */
(function () {
  "use strict";

  var FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";

  function toFa(value) {
    return String(value).replace(/[0-9]/g, function (d) {
      return FA_DIGITS[+d];
    });
  }

  function toFaDecimal(value) {
    return toFa(String(Math.round(value * 100) / 100)).replace(".", "٫");
  }

  /* ابزارهای کمکی مشترک برای ساختن صحنه با JSXGraph */
  function helpers(board) {
    var still = { fixed: true, highlight: false };
    return {
      toFa: toFa,
      toFaDecimal: toFaDecimal,
      point: function (x, y, color) {
        return board.create("point", [x, y], Object.assign({}, still, {
          size: 4, strokeWidth: 0, fillColor: color || "#8a4f20",
          name: "", withLabel: false, visible: false
        }));
      },
      segment: function (a, b, color, width, dash) {
        return board.create("segment", [a, b], Object.assign({}, still, {
          strokeColor: color || "#2b5c59", strokeWidth: width || 3,
          dash: dash ? 2 : 0, visible: false,
          point1: { visible: false }, point2: { visible: false }
        }));
      },
      label: function (x, y, text, color, size, anchor) {
        return board.create("text", [x, y, text], Object.assign({}, still, {
          fontSize: size || 14, strokeColor: color || "#241f1a",
          anchorX: anchor || "middle", anchorY: "middle",
          visible: false, cssStyle: "font-weight:700"
        }));
      },
      curve: function (fn, color, width) {
        return board.create("functiongraph", [fn], Object.assign({}, still, {
          strokeColor: color || "#2b5c59", strokeWidth: width || 3,
          visible: false
        }));
      },
      /* ابزارهای فصل ۲: خط‌چین، شکستهٔ خطی، فلش و نوار بازه */
      dashed: function (a, b, color) {
        return board.create("segment", [a, b], Object.assign({}, still, {
          strokeColor: color || "#b7791f", strokeWidth: 1.6, dash: 2,
          visible: false, point1: { visible: false }, point2: { visible: false }
        }));
      },
      polyline: function (points, color, width) {
        return board.create("curve", [points.map(function (p) { return p[0]; }),
                                      points.map(function (p) { return p[1]; })],
          Object.assign({}, still, {
            strokeColor: color || "#2b5c59", strokeWidth: width || 3, visible: false
          }));
      },
      arrow: function (a, b, color) {
        return board.create("arrow", [a, b], Object.assign({}, still, {
          strokeColor: color || "#8a4f20", strokeWidth: 2, visible: false,
          lastArrow: { type: 2, size: 5 }
        }));
      },
      band: function (x1, x2, y, color) {
        return board.create("segment", [[x1, y], [x2, y]], Object.assign({}, still, {
          strokeColor: color || "#b7791f", strokeWidth: 8, lineCap: "butt",
          visible: false, point1: { visible: false }, point2: { visible: false }
        }));
      },
      hollow: function (x, y, color) {
        var pt = board.create("point", [x, y], Object.assign({}, still, {
          size: 4, strokeWidth: 2, strokeColor: color || "#8a4f20",
          fillColor: "#fcf9f3", name: "", withLabel: false, visible: false
        }));
        return pt;
      },
      show: function (list, flag) {
        for (var i = 0; i < list.length; i++) list[i].setAttribute({ visible: !!flag });
      },
      /* محورهای ساده؛ همیشه دیده می‌شوند تا صحنه از همان اول پر نباشد و خالی نماند. */
      axes: function (xmin, xmax, ymin, ymax, tickX, tickY) {
        board.create("segment", [[xmin, 0], [xmax, 0]],
          Object.assign({}, still, { strokeColor: "#8a8175", strokeWidth: 1.6, visible: true,
            point1: { visible: false }, point2: { visible: false } }));
        board.create("segment", [[0, ymin], [0, ymax]],
          Object.assign({}, still, { strokeColor: "#8a8175", strokeWidth: 1.6, visible: true,
            point1: { visible: false }, point2: { visible: false } }));
        var ticks = [];
        var stepX = tickX || 1;
        for (var x = Math.ceil(xmin); x <= xmax; x += stepX) {
          if (x === 0) continue;
          ticks.push(board.create("text", [x, -0.5, String(x)], Object.assign({}, still, {
            fontSize: 11, strokeColor: "#8a8175", anchorX: "middle", visible: true
          })));
        }
        var stepY = tickY || 1;
        for (var y = Math.ceil(ymin); y <= ymax; y += stepY) {
          if (y === 0) continue;
          ticks.push(board.create("text", [-0.35, y, String(y)], Object.assign({}, still, {
            fontSize: 11, strokeColor: "#8a8175", anchorX: "right", visible: true
          })));
        }
        return ticks;
      }
    };
  }

  function start(board, cfg) {
    var hook = cfg.hook;
    var byId = function (id) { return document.getElementById(id); };
    var caption = byId(hook + "-caption");
    var stepNum = byId(hook + "-stepnum");
    var slider = cfg.slider ? byId(hook + "-" + cfg.slider.id) : null;
    var sliderOut = cfg.slider ? byId(hook + "-" + cfg.slider.out) : null;
    var pick = function (action) { return document.querySelector('[data-' + hook + '="' + action + '"]'); };
    var playBtn = pick("play");
    var prevBtn = pick("prev");
    var nextBtn = pick("next");
    var speedBtn = pick("speed");
    var resetBtn = pick("reset");

    var reduceMotion =
      document.documentElement.getAttribute("data-reduce-motion") === "true" ||
      (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    var steps = cfg.steps || [];
    var scene = cfg.scene(board, helpers(board));
    var state = {
      step: 0,
      speed: 1,
      timer: null,
      value: cfg.slider ? cfg.slider.start : 0,
      reduceMotion: reduceMotion
    };

    function stepValue(index) {
      var step = steps[Math.min(index, steps.length - 1)];
      if (cfg.slider && step && typeof step.value === "number") return step.value;
      return state.value;
    }

    function captionText() {
      var step = steps[state.step];
      if (!step) return "";
      return typeof step.text === "function" ? step.text(state) : step.text;
    }

    function sync() {
      if (stepNum) stepNum.textContent = toFa(state.step + 1) + " / " + toFa(steps.length);
      if (caption) caption.textContent = captionText();
      if (slider) slider.value = String(state.value);
      if (sliderOut && cfg.slider) sliderOut.textContent = cfg.slider.format(state.value);
    }

    function draw() {
      if (scene && typeof scene.paint === "function") scene.paint(state);
      if (scene && typeof scene.stepCue === "function") scene.stepCue(state);
      sync();
    }

    function goTo(index) {
      state.step = Math.max(0, Math.min(steps.length - 1, index));
      state.value = stepValue(state.step);
      draw();
    }

    function stop() {
      if (state.timer) {
        window.clearInterval(state.timer);
        state.timer = null;
      }
      if (playBtn) playBtn.textContent = "پخش";
    }

    function startTimer() {
      if (state.timer || !steps.length) return;
      if (state.step >= steps.length - 1) goTo(0);
      if (playBtn) playBtn.textContent = "مکث";
      state.timer = window.setInterval(function () {
        if (state.step >= steps.length - 1) { stop(); return; }
        goTo(state.step + 1);
      }, 3000 / state.speed);
    }

    if (playBtn) playBtn.onclick = function () { if (state.timer) stop(); else startTimer(); };
    if (prevBtn) prevBtn.onclick = function () { stop(); goTo(state.step - 1); };
    if (nextBtn) nextBtn.onclick = function () { stop(); goTo(state.step + 1); };
    if (speedBtn) speedBtn.onclick = function () {
      state.speed = state.speed === 4 ? 1 : state.speed * 2;
      speedBtn.textContent = "سرعت " + toFa(state.speed) + "×";
      if (state.timer) { stop(); startTimer(); }
    };
    if (resetBtn) resetBtn.onclick = function () { stop(); goTo(0); };
    if (slider) slider.oninput = function () {
      stop();
      state.value = Number(slider.value) || 0;
      if (scene && typeof scene.onSlider === "function") scene.onSlider(state);
      draw();
    };

    var host = byId("lesson-graph-board");
    if ("IntersectionObserver" in window && host) {
      new window.IntersectionObserver(function (entries) {
        if (entries[0] && !entries[0].isIntersecting) stop();
      }).observe(host);
    }

    goTo(0);
  }

  window.Hesaban1Stage = { start: start, toFa: toFa, toFaDecimal: toFaDecimal };
})();
