/* تابع جزء صحیح — نمودار پلکانی */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2floor",
    slider: { id: "x", out: "xval", min: -30, max: 30, start: -12,
      format: function (v) { return "x = " + window.Hesaban1Stage.toFaDecimal(v / 10); } },
    steps: [
      { text: "جزء صحیح [x] بزرگ‌ترین عدد صحیحی است که از x بیشتر نیست." },
      { text: "روی هر بازهٔ یک‌واحدی، ارتفاع ثابت است؛ نتیجه یک نمودار پلکانی." },
      { text: "سر چپ هر پله توپر و سر راستش توخالی است تا تابع بودن حفظ شود." },
      { text: "برای اعداد منفی، گرد کردن به پایین یعنی کوچک‌تر: [−۱٫۲] = −۲." },
      { text: "دامنهٔ تابع ℝ است و بردش فقط اعداد صحیح." },
      { text: "اسلایدر را بکش و ببین مقدار تابع هنگام عبور از هر عدد صحیح یک واحد می‌پرد." }
    ],
    scene: function (b, h) {
      h.axes(-3.2, 3.2, -3.4, 3.4, 1, 1);
      var pieces = [];
      for (var n = -3; n <= 2; n++) {
        pieces.push(h.segment([n, n], [n + 1, n], "#2b5c59", 3));
        pieces.push(h.hollow(n + 1, n, "#2b5c59"));
        pieces.push(h.point(n, n, "#2b5c59"));
      }
      h.show(pieces, true);
      var guide = h.dashed([-1.2, 0], [-1.2, -2], "#b7791f");
      var dot = h.point(-1.2, -2, "#c0392b");
      var valueLabel = h.label(0.3, 2.6, "[−۱٫۲] = −۲", "#c0392b", 14, "left");
      return {
        onSlider: function (state) {
          var x = state.value / 10;
          var y = Math.floor(x);
          dot.moveTo([x, y]);
          guide.setFirstPoint([x, 0]); guide.setSecondPoint([x, y]);
          valueLabel.setText("[" + window.Hesaban1Stage.toFaDecimal(x) + "] = " + window.Hesaban1Stage.toFa(y).replace("-", "−"));
        },
        paint: function (state) {
          h.show([guide, dot, valueLabel], state.step >= 5);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
