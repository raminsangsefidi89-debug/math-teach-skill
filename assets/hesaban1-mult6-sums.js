/* مجموع اعداد طبیعی دو رقمی مضرب ۶ — انیمیشن جفت‌کردن جمله‌ها
   سؤال: مجموع همهٔ اعداد طبیعی دو رقمی که مضرب ۶ هستند چند است؟
   دنباله: ۱۲، ۱۸، …، ۹۶ — پانزده جمله — جواب ۸۱۰ */
window.initCustomMathGraph = function (board) {
  "use strict";

  var byId = function (id) { return document.getElementById(id); };
  var host = byId("lesson-graph-board");
  var caption = byId("mult6-caption");
  var stepNum = byId("mult6-stepnum");
  var countOut = byId("mult6-count");
  var slider = byId("mult6-terms");
  var playBtn = document.querySelector('[data-mult6="play"]');
  var prevBtn = document.querySelector('[data-mult6="prev"]');
  var nextBtn = document.querySelector('[data-mult6="next"]');
  var speedBtn = document.querySelector('[data-mult6="speed"]');
  var resetBtn = document.querySelector('[data-mult6="reset"]');

  var reduceMotion =
    document.documentElement.getAttribute("data-reduce-motion") === "true" ||
    (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  var A1 = 12, D = 6, N = 15;
  var FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";
  var toFa = function (value) {
    var text = String(value);
    return text.replace(/[0-9]/g, function (digit) { return FA_DIGITS[+digit]; });
  };
  var term = function (i) { return A1 + (i - 1) * D; };
  var sumTo = function (k) { return k * (A1 + term(k)) / 2; };
  var HEIGHT = function (i) { return term(i) / 10; };

  var PAIR_COLORS = ["#b7791f", "#2b5c59", "#8a4f20", "#2e8b57", "#6b4c9a", "#c0392b", "#1f6f8b"];
  var CENTER_COLOR = "#d9a441";

  var STEPS = [
    { text: "پانزده جمله داریم؛ هر میله یک جمله از دنبالهٔ دو رقمی مضرب ۶ است: ۱۲، ۱۸، ۲۴ تا ۹۶." },
    { text: "جملهٔ اول ۱۲ و جملهٔ آخر ۹۶ است؛ فاصلهٔ هر دو جملهٔ پشت‌سرهم ۶ است." },
    { text: "شمارهٔ جملهٔ آخر را پیدا کنیم: ۹۶ = ۱۲ + (n − ۱) × ۶ → n = ۱۵." },
    { text: "حالا دو سر را جفت می‌کنیم: ۱۲ + ۹۶ = ۱۰۸ و ۱۸ + ۹۰ = ۱۰۸؛ هر جفت از دو سر هم ۱۰۸ می‌شود." },
    { text: "هفت جفت داریم: ۷ × ۱۰۸ = ۷۵۶ و یک جملهٔ وسط که جفت ندارد: ۵۴." },
    { text: "پس مجموع می‌شود ۷۵۶ + ۵۴ = ۸۱۰. همین شد جواب سؤال." },
    { text: "با فرمول هم: S = n (a₁ + aₙ) ÷ ۲ = ۱۵ × ۱۰۸ ÷ ۲ = ۸۱۰." },
    { text: "اسلایدر را بکش: هر جا بایستی، جمع همان چند جمله را می‌بینی. مجموع ۱۵ جمله ۸۱۰ است." }
  ];

  var still = { fixed: true, highlight: false };
  var state = { step: 0, k: N, shown: 0, speed: 1, timer: null, raf: null };

  board.suspendUpdate();
  board.create("segment", [[0, 0], [16.4, 0]], Object.assign({}, still, {
    strokeColor: "#241f1a", strokeWidth: 2
  }));

  var bars = [];
  var labels = [];
  var labelSlot = [1, 8, 15];
  for (var i = 1; i <= N; i++) {
    var color = i === 8 ? CENTER_COLOR : PAIR_COLORS[Math.min(i, N + 1 - i) - 1];
    bars.push(board.create("segment", [[i, 0], [i, HEIGHT(i)]], Object.assign({}, still, {
      strokeWidth: 7, strokeColor: color, lineCap: "round", visible: false,
      point1: { visible: false }, point2: { visible: false }
    })));
    if (labelSlot.indexOf(i) !== -1) {
      labels.push(board.create("text", [i, HEIGHT(i) + 0.55, toFa(term(i))], Object.assign({}, still, {
        fontSize: 12, anchorX: "middle", strokeColor: "#241f1a",
        visible: false, cssStyle: "font-weight:700"
      })));
    }
  }

  var formula = board.create("text", [0.1, 10.4, "S = n (a₁ + aₙ) ÷ ۲"], Object.assign({}, still, {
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
      labels[l].setAttribute({ visible: state.step >= 1 && state.shown >= N });
    }
    formula.setAttribute({ visible: state.step >= 6 });
    board.unsuspendUpdate();
    board.update();
  }

  function captionText() {
    var base = STEPS[state.step].text;
    var k = Math.max(1, state.k);
    if (state.step === 7 || state.k < N) {
      base += " — با " + toFa(k) + " جمله: " + toFa(term(1)) + " تا " + toFa(term(k)) +
        " → مجموع " + toFa(sumTo(k));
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
    var duration = 320 + Math.abs(target - from) * 40;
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
    state.k = N;
    sync();
    animateTo(state.k);
    /* گام ۰ و ۷ همهٔ میله‌ها یکدست‌اند؛ گام ۱ و ۲ فقط دو سر پررنگ است؛
       از گام ۳ که جفت‌کردن شروع می‌شود رنگ جفت‌ها کامل دیده می‌شود. */
    var dimSides = state.step === 1 || state.step === 2;
    for (var b = 0; b < bars.length; b++) {
      var strong = !dimSides || b === 0 || b === N - 1;
      bars[b].setAttribute({ strokeOpacity: strong ? 1 : 0.35 });
    }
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
    }, 2600 / state.speed);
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
    state.k = Math.min(N, Math.max(1, parseInt(slider.value, 10) || 1));
    sync();
    animateTo(state.k);
    for (var d = 0; d < bars.length; d++) bars[d].setAttribute({ strokeOpacity: 1 });
  };

  if ("IntersectionObserver" in window && host) {
    new window.IntersectionObserver(function (entries) {
      if (entries[0] && !entries[0].isIntersecting) stop();
    }).observe(host);
  }

  goTo(0);
};
