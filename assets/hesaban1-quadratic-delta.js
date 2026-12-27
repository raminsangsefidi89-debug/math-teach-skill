/* حل معادلهٔ درجه دوم با دلتا — همان معادلهٔ سؤال ۱-الف امتحان نهایی حسابان ۱، خرداد ۱۴۰۳
   4x² − 3x − 7 = 0 → Δ = ۱۲۱ → ریشه‌ها ۷/۴ و −۱ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "delta",
    slider: {
      id: "a", out: "aval", min: 1, max: 6, start: 4,
      format: function (value) { return "a = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "ریشه‌های 4x² − 3x − 7 = 0 را با فرمول حل پیدا می‌کنیم؛ نمودار سهمی دو ریشه را نشان می‌دهد." },
      { text: "دلتا را حساب می‌کنیم: Δ = b² − 4ac = ۹ + ۱۱۲ = ۱۲۱؛ مثبت است، پس دو ریشهٔ حقیقی داریم." },
      { text: "ریشهٔ دلتا ۱۱ است؛ در فرمول حل جای می‌گیرد: x = (۳ ± ۱۱)/۸." },
      { text: "حالت مثبت: (۳ + ۱۱)/۸ = ۷/۴؛ حالت منفی: (۳ − ۱۱)/۸ = −۱." },
      { text: "بررسی با ویتا: ۷/۴ + (−۱) = ۳/۴ و ۷/۴ × (−۱) = −۷/۴؛ درست است." },
      { text: "با تغییر a، شکل سهمی و مقدار دلتا عوض می‌شود؛ دلتا هرگز منفی نمی‌شود، چون ۹ + ۲۸a است." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      var A = 4;
      helpers.axes(-3, 4, -8, 16, 1, 4);
      var curve = helpers.curve(function (x) { return A * x * x - 3 * x - 7; }, "#2b5c59", 3.2);
      curve.setAttribute({ visible: true });
      var deltaLabel = helpers.label(-2.8, 14.2, "Δ = ۱۲۱", "#8a4f20", 16, "left");
      var formulaLabel = helpers.label(-2.8, 12.2, "x = (۳ ± √Δ)/۸", "#2b5c59", 14, "left");
      var rootsLabel = helpers.label(-2.8, 10.2, "ریشه‌ها: ۷/۴ و −۱", "#b7791f", 16, "left");
      var rootA = helpers.point(-1, 0, "#b7791f");
      var rootB = helpers.point(1.75, 0, "#b7791f");
      var vertex = helpers.point(0.375, -8.5625, "#8a4f20");
      var checkLabel = helpers.label(-2.8, 8.2, "جمع ۳/۴ ، ضرب −۷/۴", "#2b5c59", 13, "left");

      function refresh() {
        var disc = 9 + 28 * A;
        var r1 = (3 - Math.sqrt(disc)) / (2 * A);
        var r2 = (3 + Math.sqrt(disc)) / (2 * A);
        rootA.moveTo([r1, 0]);
        rootB.moveTo([r2, 0]);
        vertex.moveTo([3 / (2 * A), -(disc) / (4 * A)]);
        deltaLabel.setText("Δ = " + window.Hesaban1Stage.toFa(disc));
        rootsLabel.setText("ریشه‌ها: " + window.Hesaban1Stage.toFaDecimal(r1) + " و " + window.Hesaban1Stage.toFaDecimal(r2));
      }

      return {
        onSlider: function (state) { A = state.value; refresh(); },
        paint: function (state) {
          var step = state.step;
          h.show([deltaLabel], step >= 1);
          h.show([formulaLabel], step >= 2);
          h.show([rootA, rootB], step >= 3);
          h.show([rootsLabel], step >= 3);
          h.show([checkLabel], step >= 4);
          h.show([vertex], step >= 5);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
