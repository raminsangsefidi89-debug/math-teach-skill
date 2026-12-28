/* نمودارخوانی: دامنه، برد، یک‌به‌یک و وارون */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2read",
    slider: { id: "y", out: "yval", min: -10, max: 50, start: 30,
      format: function (v) { return "y = " + window.Hesaban1Stage.toFaDecimal(v / 10); } },
    steps: [
      { text: "این نمودار از سه تکه ساخته شده است؛ اول دامنه را از سایهٔ محور x می‌خوانیم." },
      { text: "دامنه از −۳ تا ۴ است؛ نقطهٔ توخالی در x=۲ آن مقدار را از دامنه جدا نمی‌کند." },
      { text: "برد را از سایهٔ محور y می‌خوانیم: از −۱ تا ۵." },
      { text: "برای یک‌به‌یک بودن، خط افقی می‌کشیم؛ اگر دو برخورد داشت، یک‌به‌یک نیست." },
      { text: "اینجا خط y=۳ در دو نقطه نمودار را قطع می‌کند، پس تابع یک‌به‌یک نیست و وارون ندارد." },
      { text: "اسلایدر را بکش و ببین کدام ارتفاع‌ها دو برخورد دارند." }
    ],
    scene: function (b, h) {
      h.axes(-4, 5, -2, 6, 1, 1);
      var shape = h.polyline([[-3, -1], [-1, 3], [1, 3], [2, 5], [4, 1]], "#2b5c59", 3);
      shape.setAttribute({ visible: true });
      var hollowIn = h.hollow(1, 3, "#2b5c59");
      var guide = h.dashed([-4, 3], [5, 3], "#b7791f");
      var i1 = h.point(-1, 3, "#c0392b");
      var i2 = h.point(1.5, 3, "#c0392b");
      var domLabel = h.label(-3.9, 5.4, "D = [−۳، ۴]", "#8a4f20", 13, "left");
      var ranLabel = h.label(-3.9, 4.6, "R = [−۱، ۵]", "#8a4f20", 13, "left");
      var verdict = h.label(-3.9, 3.8, "خط افقی دو برخورد ⇒ یک‌به‌یک نیست", "#c0392b", 12, "left");
      return {
        onSlider: function (state) {
          var y = state.value / 10;
          guide.setFirstPoint([-4, y]); guide.setSecondPoint([5, y]);
        },
        paint: function (state) {
          var step = state.step;
          h.show([domLabel], step >= 1);
          h.show([ranLabel], step >= 2);
          h.show([guide], step >= 3);
          h.show([i1, i2], step >= 4);
          h.show([verdict], step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
