/* تابع چیست؟ — دامنه، برد و برابری دو تابع (سؤال ۲-ب نهایی خرداد ۱۴۰۳) */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2func",
    slider: { id: "x", out: "xval", min: 0, max: 100, start: 50,
      format: function (v) { return "x = " + window.Hesaban1Stage.toFaDecimal(v / 100); } },
    steps: [
      { text: "دو تابع f(x)=x² و g(x)=x را روی دامنهٔ [۰،۱] می‌بینیم؛ دامنه و برد هر دو همان بازه است." },
      { text: "برای تابع بودن، هر x باید فقط یک y بدهد؛ هر دو نمودار از آزمون خط عمودی رد می‌شوند." },
      { text: "در x = ۰٫۵ تابع اول ۰٫۲۵ می‌دهد و دومی ۰٫۵؛ یعنی ضابطه‌ها یکی نیستند." },
      { text: "پس دامنه و برد برابر، به‌تنهایی برابری دو تابع را ثابت نمی‌کند." },
      { text: "برای برابری، سه شرط لازم است: دامنهٔ یکسان، برد یکسان و ضابطهٔ هم‌ارز." },
      { text: "اسلایدر را بکش؛ هر جا دو نمودار از هم جدا شوند، دو تابع برابر نیستند." }
    ],
    scene: function (b, h) {
      h.axes(0, 1.2, 0, 1.2, 0.2, 0.2);
      var f = h.curve(function (x) { return x * x; }, "#2b5c59", 3);
      var g = h.curve(function (x) { return x; }, "#b7791f", 3);
      f.setAttribute({ visible: true }); g.setAttribute({ visible: true });
      var dotF = h.point(0.5, 0.25, "#2b5c59");
      var dotG = h.point(0.5, 0.5, "#b7791f");
      var tie = h.dashed([0.5, 0], [0.5, 0.5], "#8a8175");
      var labelF = h.label(0.62, 0.3, "f = ۰٫۲۵", "#2b5c59", 13, "left");
      var labelG = h.label(0.62, 0.55, "g = ۰٫۵", "#b7791f", 13, "left");
      var verdict = h.label(0.02, 1.08, "دامنه و برد برابر، ولی تابع‌ها برابر نیستند", "#c0392b", 12, "left");
      return {
        onSlider: function (state) {
          var x = Math.max(0, state.value) / 100;
          dotF.moveTo([x, x * x]); dotG.moveTo([x, x]);
          tie.setFirstPoint([x, 0]); tie.setSecondPoint([x, x]);
          labelF.moveTo([Math.min(x + 0.05, 0.95), x * x + 0.05]);
          labelF.setText("f = " + window.Hesaban1Stage.toFaDecimal(x * x));
          labelG.moveTo([Math.min(x + 0.05, 0.95), x + 0.05]);
          labelG.setText("g = " + window.Hesaban1Stage.toFaDecimal(x));
        },
        paint: function (state) {
          h.show([dotF, dotG, tie, labelF, labelG], state.step >= 2);
          h.show([verdict], state.step >= 3);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
