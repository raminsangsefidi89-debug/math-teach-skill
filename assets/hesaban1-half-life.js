/* نیمه‌عمر و دنبالهٔ هندسی — جرم باقی‌مانده پس از ۳۰۰ سال
   سؤال: نیمه‌عمر ۳۰ سال، نمونهٔ ۱۲۸ میلی‌گرمی؛ پس از ۳۰۰ سال چند میلی‌گرم می‌ماند؟
   دنبالهٔ هندسی با a₁ = ۱۲۸ و r = ۱/۲ — ده نیمه‌عمر — جواب ۰٫۱۲۵ میلی‌گرم */
window.initCustomMathGraph = function (board) {
  "use strict";

  var byId = function (id) { return document.getElementById(id); };
  var host = byId("lesson-graph-board");
  var caption = byId("halflife-caption");
  var stepNum = byId("halflife-stepnum");
  var countOut = byId("halflife-count");
  var slider = byId("halflife-steps");
  var playBtn = document.querySelector('[data-halflife="play"]');
  var prevBtn = document.querySelector('[data-halflife="prev"]');
  var nextBtn = document.querySelector('[data-halflife="next"]');
  var speedBtn = document.querySelector('[data-halflife="speed"]');
  var resetBtn = document.querySelector('[data-halflife="reset"]');

  var reduceMotion =
    document.documentElement.getAttribute("data-reduce-motion") === "true" ||
    (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  var A1 = 128, RATIO = 0.5, HALF_LIVES = 10;
  var FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
  var toFa = function (value) {
    return String(value).replace(/[0-9]/g, function (d) { return FA_DIGITS[+d]; });
  };
  var toFaDecimal = function (value) { return toFa(value).replace(".", "٫"); };
  var massAfter = function (k) { return A1 * Math.pow(RATIO, k); };
  var massText = function (k) {
    var m = massAfter(k);
    return Number.isInteger(m) ? toFa(m) : toFaDecimal(String(Math.round(m * 1000) / 1000));
  };

  var BAR_COLORS = ["#2b5c59", "#2e7d6e", "#3d8f7a", "#4f9e86", "#66ac91",
                    "#7fb99d", "#98c6a9", "#b0d2b6", "#c6dcc2", "#dbe6ce", "#efe9d6"];
  var FINAL_COLOR = "#b7791f";

  var STEPS = [
    { text: "نیمه‌عمر ۳۰ سال است؛ یعنی هر ۳۰ سال، نصفِ ماده از بین می‌رود و نصفش می‌ماند. بار اول ۱۲۸ میلی‌گرم داریم." },
    { text: "۳۰۰ سال چند نیمه‌عمر است؟ ۳۰۰ ÷ ۳۰ = ۱۰؛ پس ده بار نصف‌شدن داریم." },
    { text: "جرم‌ها یک دنبالهٔ هندسی می‌سازند: ۱۲۸، ۶۴، ۳۲، ۱۶ و… ؛ جملهٔ اول ۱۲۸ و نسبت ۱/۲ است." },
    { text: "جملهٔ عمومی: aₙ = a₁ × r به توان (n−۱). از لحظهٔ صفر شروع می‌کنیم، پس ده نصف‌شدن یعنی توان ۱۰." },
    { text: "۲ به توان ۱۰ می‌شود ۱۰۲۴؛ پس ۱۲۸ تقسیم بر ۱۰۲۴ برابر ۰٫۱۲۵ می‌شود." },
    { text: "جواب: ۰٫۱۲۵ میلی‌گرم. اسلایدر را بکش: هر نیمه‌عمر، میله را نصف می‌کند و بعد از ده نیمه‌عمر می‌رسیم به ۰٫۱۲۵." }
  ];

  var still = { fixed: true, highlight: false };
  var state = { step: 0, k: HALF_LIVES, shown: 0, speed: 1, timer: null, raf: null };

  board.suspendUpdate();
  board.create("segment", [[-0.4, 0], [11, 0]], Object.assign({}, still, {
    strokeColor: "#241f1a", strokeWidth: 2
  }));

  var bars = [];
  var labels = [];
  for (var i = 0; i <= HALF_LIVES; i++) {
    var h = massAfter(i);
    bars.push(board.create("segment", [[i, 0], [i, Math.max(h, 0.6)]], Object.assign({}, still, {
      strokeWidth: 26, strokeColor: i === HALF_LIVES ? FINAL_COLOR : BAR_COLORS[i],
      lineCap: "butt", visible: false,
      point1: { visible: false }, point2: { visible: false }
    })));
    if (i === 0 || i === 3 || i === 10) {
      labels.push(board.create("text", [i, 134, massText(i)], Object.assign({}, still, {
        fontSize: 13, anchorX: "middle", strokeColor: "#241f1a",
        visible: false, cssStyle: "font-weight:700"
      })));
    }
  }

  var formula = board.create("text", [-0.3, 120, "m = ۱۲۸ × (۱/۲)¹⁰ = ۰٫۱۲۵"], Object.assign({}, still, {
    fontSize: 15, anchorX: "left", strokeColor: "#2b5c59", visible: false,
    cssStyle: "font-weight:700"
  }));
  board.unsuspendUpdate();

  function paint() {
    board.suspendUpdate();
    for (var j = 0; j < bars.length; j++) {
      bars[j].setAttribute({ visible: j < state.shown });
    }
    for (var l = 0; l < labels.length; l++) {
      labels[l].setAttribute({ visible: state.step >= 3 && state.shown >= HALF_LIVES + 0.99 });
    }
    formula.setAttribute({ visible: state.step >= 4 });
    board.unsuspendUpdate();
    board.update();
  }

  function captionText() {
    var base = STEPS[state.step].text;
    var k = Math.max(0, state.k);
    if (state.step === 5 || k < HALF_LIVES) {
      base += " — با " + toFa(k) + " نیمه‌عمر (" + toFa(k * 30) + " سال): " + massText(k) + " میلی‌گرم";
    }
    return base;
  }

  function sync() {
    if (stepNum) stepNum.textContent = toFa(state.step + 1) + " / " + toFa(STEPS.length);
    if (caption) caption.textContent = captionText();
    if (countOut) countOut.textContent = toFa(state.k);
    if (slider && String(state.k) !== slider.value) slider.value = String(state.k);
  }

  function animateTo(target, done) {
    if (state.raf) { window.cancelAnimationFrame(state.raf); state.raf = null; }
    if (reduceMotion || Math.abs(target - state.shown) < 0.01) {
      state.shown = target;
      paint();
      if (done) done();
      return;
    }
    var from = state.shown;
    var start = null;
    var duration = 320 + Math.abs(target - from) * 60;
    var tick = function (time) {
      if (start === null) start = time;
      var p = Math.min(1, (time - start) / duration);
      var eased = 1 - Math.pow(1 - p, 3);
      state.shown = from + (target - from) * eased;
      paint();
      if (p < 1) state.raf = window.requestAnimationFrame(tick);
      else { state.raf = null; if (done) done(); }
    };
    state.raf = window.requestAnimationFrame(tick);
  }

  function goTo(step) {
    state.step = Math.min(STEPS.length - 1, Math.max(0, step));
    /* در گام‌های اول فقط چند میله دیده می‌شود تا مفهوم نصف‌شدن جا بیفتد. */
    state.k = state.step <= 1 ? Math.min(HALF_LIVES, state.step === 0 ? 1 : 2) : HALF_LIVES;
    sync();
    animateTo(state.k + 1);
  }

  function stop() {
    if (state.timer) { window.clearInterval(state.timer); state.timer = null; }
    if (playBtn) playBtn.textContent = "پخش";
  }

  function start() {
    if (state.timer) return;
    if (state.step >= STEPS.length - 1) goTo(0);
    if (playBtn) playBtn.textContent = "مکث";
    state.timer = window.setInterval(function () {
      if (state.step >= STEPS.length - 1) { stop(); return; }
      goTo(state.step + 1);
    }, 2800 / state.speed);
  }

  if (playBtn) playBtn.onclick = function () { state.timer ? stop() : start(); };
  if (prevBtn) prevBtn.onclick = function () { stop(); goTo(state.step - 1); };
  if (nextBtn) nextBtn.onclick = function () { stop(); goTo(state.step + 1); };
  if (speedBtn) speedBtn.onclick = function () {
    state.speed = state.speed === 4 ? 1 : state.speed * 2;
    speedBtn.textContent = "سرعت " + toFa(state.speed) + "×";
    if (state.timer) { stop(); start(); }
  };
  if (resetBtn) resetBtn.onclick = function () { stop(); goTo(0); };

  if (slider) slider.oninput = function () {
    stop();
    state.k = Math.min(HALF_LIVES, Math.max(0, parseInt(slider.value, 10) || 0));
    sync();
    animateTo(state.k + 1);
  };

  if ("IntersectionObserver" in window && host) {
    new window.IntersectionObserver(function (entries) {
      if (entries[0] && !entries[0].isIntersecting) stop();
    }).observe(host);
  }

  goTo(0);
};
