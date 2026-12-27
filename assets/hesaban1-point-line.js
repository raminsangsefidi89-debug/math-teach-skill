/* فاصلهٔ نقطه از خط — امتحان نهایی حسابان ۱، خرداد ۱۴۰۳، سؤال ۶
   A(−2,4) و خط 4x − 3y + 12 = 0 → فاصله ۸/۵ = ۱٫۶ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "pointline",
    slider: {
      id: "x", out: "xval", min: -6, max: 4, start: -2,
      format: function (value) { return "x₀ = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "نقطهٔ A(−۲، ۴) و خط 4x − 3y + 12 = 0 را می‌بینیم؛ فاصله یعنی کوتاه‌ترین پاره، عمود بر خط." },
      { text: "مخرج فرمول: ریشهٔ a² + b² = ریشهٔ ۱۶ + ۹ = ۵." },
      { text: "صورت: جای‌گذاری مختصات A در معادلهٔ خط و گرفتن قدرمطلق." },
      { text: "صورت ۸ می‌شود؛ پس فاصله ۸/۵ = ۱٫۶ است." },
      { text: "پارهٔ عمود از A تا خط، همان فاصله است؛ با تغییر x₀ نقطه جابه‌جا می‌شود و فاصله عوض می‌شود." },
      { text: "اگر نقطه روی خط بیفتد، صورت صفر می‌شود و فاصله صفر است — امتحان کن: x₀ = ۰." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      helpers.axes(-6, 5, -4, 9, 2, 2);
      var lineCurve = helpers.curve(function (x) { return (4 * x + 12) / 3; }, "#2b5c59", 3);
      lineCurve.setAttribute({ visible: true });
      var aPoint = helpers.point(-2, 4, "#b7791f");
      var foot = helpers.point(-0.72, 3.04, "#8a4f20");
      var drop = helpers.segment([-2, 4], [-0.72, 3.04], "#c0392b", 2.2, true);
      var aLabel = helpers.label(-2.9, 4.6, "A(−۲ ، ۴)", "#b7791f", 14, "right");
      var distLabel = helpers.label(-2.4, 5.9, "d = ۸/۵ = ۱٫۶", "#c0392b", 15, "left");
      var formulaLabel = helpers.label(-5.7, 8.2, "d = |ax₀+by₀+c| / √(a²+b²)", "#2b5c59", 13, "left");

      return {
        onSlider: function (state) {
          var x0 = state.value, y0 = 4;
          var signed = (4 * x0 - 3 * y0 + 12) / 25;
          var fx = x0 - 16 * signed, fy = y0 + 12 * signed;
          aPoint.moveTo([x0, y0]);
          foot.moveTo([fx, fy]);
          drop.setFirstPoint([x0, y0]);
          drop.setSecondPoint([fx, fy]);
          aLabel.moveTo([x0 - 0.9, y0 + 0.6]);
          aLabel.setText("A(" + window.Hesaban1Stage.toFa(x0) + " ، ۴)");
          var d = Math.abs(4 * x0 - 12 + 12) / 5;
          distLabel.moveTo([Math.min(x0 + 0.4, 3.2), 5.9]);
          distLabel.setText("d = " + window.Hesaban1Stage.toFaDecimal(d));
        },
        paint: function (state) {
          var step = state.step;
          h.show([formulaLabel], step >= 1);
          h.show([aPoint, aLabel], step >= 0);
          h.show([drop, foot, distLabel], step >= 3);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
