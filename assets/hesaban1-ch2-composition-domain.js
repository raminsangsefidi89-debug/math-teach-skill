/* دامنهٔ تابع مرکب — سؤال ۸-الف نهایی خرداد ۱۴۰۳ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2compd",
    slider: { id: "x", out: "xval", min: -40, max: 40, start: 0,
      format: function (v) { return "x = " + window.Hesaban1Stage.toFaDecimal(v / 10); } },
    steps: [
      { text: "g(x) = x²−۳ و f(x) = √(۱−x)؛ برای ترکیب دو شرط داریم." },
      { text: "شرط اول: x در دامنهٔ g باشد، که همهٔ اعداد حقیقی است." },
      { text: "شرط دوم: خروجی g در دامنهٔ f بیفتد؛ یعنی ۱ − g(x) ≥ ۰." },
      { text: "پس x² − ۳ ≤ ۱ و در نتیجه x² ≤ ۴." },
      { text: "جواب: −۲ ≤ x ≤ ۲؛ دامنهٔ ترکیب بازهٔ [−۲،۲] است." },
      { text: "اسلایدر را بکش؛ هر جا g(x) از خط y=۱ بالاتر برود، ترکیب تعریف نمی‌شود." }
    ],
    scene: function (b, h) {
      h.axes(-4, 4, -4, 6, 1, 1);
      var g = h.curve(function (x) { return x * x - 3; }, "#2b5c59", 3);
      g.setAttribute({ visible: true });
      var limit = h.dashed([-4, 1], [4, 1], "#b7791f");
      limit.setAttribute({ visible: true });
      var band = h.band(-2, 2, -3.6, "#d9a441");
      var guide = h.dashed([0, -3], [0, 1], "#8a8175");
      var dot = h.point(0, -3, "#c0392b");
      var outLabel = h.label(-3.9, 5.2, "g(x) باید ≤ ۱ باشد", "#b7791f", 13, "left");
      var domLabel = h.label(-3.9, 4.2, "D = [−۲، ۲]", "#8a4f20", 14, "left");
      return {
        onSlider: function (state) {
          var x = state.value / 10;
          var y = x * x - 3;
          dot.moveTo([x, y]);
          guide.setFirstPoint([x, -3]); guide.setSecondPoint([x, Math.max(y, 1)]);
          domLabel.setText("x = " + window.Hesaban1Stage.toFaDecimal(x) + " ، g(x) = " + window.Hesaban1Stage.toFaDecimal(y) +
            (y <= 1 ? " ✓" : " ✗"));
        },
        paint: function (state) {
          h.show([band], state.step >= 4);
          h.show([guide, dot], state.step >= 5);
          h.show([outLabel], state.step >= 2);
          h.show([domLabel], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
