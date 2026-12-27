/* تابع یک‌به‌یک — سؤال ۷-الف نهایی خرداد ۱۴۰۳ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2oneone",
    slider: { id: "y", out: "yval", min: 0, max: 25, start: 4,
      format: function (v) { return "y = " + window.Hesaban1Stage.toFa(v); } },
    steps: [
      { text: "f(x) = (x−3)² با دامنهٔ x ≥ ۰؛ نمودارش نیمی از سهمی است که رأسش در x = ۳ است." },
      { text: "یک‌به‌یک یعنی هیچ خط افقی، نمودار را در دو نقطه نبرد." },
      { text: "خط y = ۴ نمودار را در دو نقطه می‌برد: x = ۱ و x = ۵." },
      { text: "پس دو ایکس متفاوت تصویر یکسان دارند و تابع یک‌به‌یک نیست." },
      { text: "اگر دامنه را [۳،∞) می‌گرفتیم، فقط شاخهٔ صعودی می‌ماند و تابع یک‌به‌یک می‌شد." },
      { text: "اسلایدر را بکش و ببین کدام ارتفاع‌ها دو برخورد دارند." }
    ],
    scene: function (b, h) {
      h.axes(-1, 7.5, -1, 12, 1, 2);
      var curve = h.curve(function (x) { return x <= 0 ? NaN : (x - 3) * (x - 3); }, "#2b5c59", 3.2);
      curve.setAttribute({ visible: true });
      var guide = h.dashed([-0.5, 4], [7, 4], "#b7791f");
      var a = h.point(1, 4, "#c0392b");
      var c = h.point(5, 4, "#c0392b");
      var la = h.label(1, 5, "x = ۱", "#c0392b", 12, "middle");
      var lc = h.label(5, 5, "x = ۵", "#c0392b", 12, "middle");
      var verdict = h.label(0.1, 11, "دو برخورد ⇒ یک‌به‌یک نیست", "#c0392b", 13, "left");
      return {
        onSlider: function (state) {
          var y = state.value / 2;
          guide.setFirstPoint([-0.5, y]); guide.setSecondPoint([7, y]);
          var d = Math.sqrt(Math.max(0, y));
          var x1 = 3 - d, x2 = 3 + d;
          var ok1 = x1 >= 0;
          a.setAttribute({ visible: y >= 0 && ok1 });
          c.setAttribute({ visible: y >= 0 });
          a.moveTo([x1, y]); c.moveTo([x2, y]);
          la.moveTo([x1, y + 1]); lc.moveTo([x2, y + 1]);
          la.setText("x = " + window.Hesaban1Stage.toFaDecimal(x1));
          lc.setText("x = " + window.Hesaban1Stage.toFaDecimal(x2));
        },
        paint: function (state) {
          h.show([guide, a, c, la, lc], state.step >= 2);
          h.show([verdict], state.step >= 3);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
