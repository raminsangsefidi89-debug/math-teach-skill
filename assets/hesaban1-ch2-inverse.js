/* وارون تابع — سؤال ۷-ب نهایی خرداد ۱۴۰۳ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2inv",
    slider: { id: "x", out: "xval", min: 1, max: 30, start: 6,
      format: function (v) { return "x = " + window.Hesaban1Stage.toFaDecimal(v / 10); } },
    steps: [
      { text: "g(x) = |x−1| + 2 با دامنهٔ x ≥ ۱؛ روی این دامنه قدرمطلق ساده می‌شود." },
      { text: "برای x ≥ ۱ داریم |x−1| = x−1، پس g(x) = x + 1." },
      { text: "این خط صعودی یک‌به‌یک است، پس وارون دارد." },
      { text: "دامنهٔ g از ۱ و بردش از ۲ شروع می‌شود؛ در وارون این دو جابه‌جا می‌شوند." },
      { text: "جای x و y را عوض می‌کنیم: x = y + 1 ⇒ g⁻¹(x) = x − 1 با x ≥ ۲." },
      { text: "اسلایدر را بکش: نقطهٔ روی g و قرینه‌اش روی وارون با هم حرکت می‌کنند." }
    ],
    scene: function (b, h) {
      h.axes(-1, 6, -1, 6, 1, 1);
      var gLine = h.curve(function (x) { return x + 1; }, "#2b5c59", 3);
      var invLine = h.curve(function (x) { return x - 1; }, "#b7791f", 3);
      gLine.setAttribute({ visible: true }); invLine.setAttribute({ visible: true });
      var diag = h.dashed([-1, -1], [6, 6], "#8a8175");
      diag.setAttribute({ visible: true });
      var pG = h.point(2, 3, "#2b5c59");
      var pInv = h.point(3, 2, "#b7791f");
      var tie = h.dashed([2, 3], [3, 2], "#c0392b");
      var labG = h.label(2.1, 3.4, "g(۲)=۳", "#2b5c59", 12, "left");
      var labI = h.label(3.1, 1.5, "g⁻¹(۳)=۲", "#b7791f", 12, "left");
      return {
        onSlider: function (state) {
          var x = Math.max(1, state.value) / 10;
          var y = x + 1;
          pG.moveTo([x, y]); pInv.moveTo([y, x]);
          tie.setFirstPoint([x, y]); tie.setSecondPoint([y, x]);
          labG.moveTo([x + 0.1, y + 0.35]);
          labG.setText("g(" + window.Hesaban1Stage.toFaDecimal(x) + ")=" + window.Hesaban1Stage.toFaDecimal(y));
          labI.moveTo([y + 0.1, x - 0.5]);
          labI.setText("g⁻¹(" + window.Hesaban1Stage.toFaDecimal(y) + ")=" + window.Hesaban1Stage.toFaDecimal(x));
        },
        paint: function (state) {
          h.show([pG, pInv, tie, labG, labI], state.step >= 5);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
