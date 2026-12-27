/* S_n bars; y unit = 50 */
window.initCustomMathGraph = function (board) {
  var host = document.getElementById("lesson-graph-board"), range = document.getElementById("seq-n"),
      text = document.getElementById("seq-text"), n = 1, timer = null, speed = 1, bars = [];
  var S = function (k) { return k * (3 * k + 7) / 2; };
  var fa = function (v) { return v.toLocaleString("fa-IR"); };
  var still = { fixed: true, highlight: false };
  var line = function (p, q, o) { return board.create("segment", [p, q], Object.assign({}, still, o,
    { point1: { visible: false }, point2: { visible: false } })); };
  board.suspendUpdate();
  line([0, 493 / 50], [22.5, 493 / 50], { strokeColor: "#c0392b", strokeWidth: 2, dash: 2 });
  board.create("text", [1, 493 / 50 + 0.8, "۴۹۳"], still);
  for (var k = 1; k <= 22; k++) bars.push(line([k, 0], [k, S(k) / 50],
    { strokeWidth: 7, strokeColor: k > 17 ? "#2e8b57" : "#b7791f", visible: k === 1 }));
  board.unsuspendUpdate();
  function show(v) {
    n = Math.min(22, Math.max(1, v)); range.value = n;
    board.suspendUpdate();
    bars.forEach(function (b, i) { b.setAttribute({ visible: i < n }); });
    board.unsuspendUpdate();
    text.textContent = fa(n) + " جمله، مجموع " + fa(S(n)) + ": " + (n < 17 ? "کمتر از ۴۹۳ (عبارت منفی)" :
      n === 17 ? "دقیقاً ۴۹۳ (ریشه، عبارت صفر)" : "بیشتر از ۴۹۳ (عبارت مثبت)");
  }
  var play = document.querySelector('[data-seq="play"]');
  function stop() { clearInterval(timer); timer = null; play.textContent = "پخش"; }
  function start() {
    if (n === 22) show(1);
    play.textContent = "مکث";
    timer = setInterval(function () { if (n === 22) stop(); else show(n + 1); }, 600 / speed);
  }
  play.onclick = function () { timer ? stop() : start(); };
  document.querySelector('[data-seq="prev"]').onclick = function () { stop(); show(n - 1); };
  document.querySelector('[data-seq="next"]').onclick = function () { stop(); show(n + 1); };
  var sp = document.querySelector('[data-seq="speed"]');
  sp.onclick = function () { speed = speed === 4 ? 1 : speed * 2; sp.textContent = "سرعت " + fa(speed) + "×";
    if (timer) { stop(); start(); } };
  range.oninput = function () { stop(); show(+range.value); };
  if ("IntersectionObserver" in window) new IntersectionObserver(function (e) {
    if (!e[0].isIntersecting && timer) stop(); }).observe(host);
  show(1);
};
