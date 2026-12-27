/* قدرمطلق و تابع‌بودن — امتحان نهایی حسابان ۱، خرداد ۱۴۰۳، سؤال ۱-ب
   |y| = x + 1 → y = ±(x+1) ؛ هر x دو y دارد، پس تابع نیست */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "absrel",
    slider: {
      id: "x", out: "xval", min: -1, max: 6, start: 3,
      format: function (value) { return "x = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "می‌خواهیم بدانیم رابطهٔ |y| = x + 1، y را تابعی از x می‌کند یا نه." },
      { text: "قدرمطلق دو جواب دارد: y = +(x+1) یا y = −(x+1)؛ پس نمودار دو نیم‌خط است." },
      { text: "دامنه: سمت راست قدرمطلق نامنفی است، پس x ≥ −۱." },
      { text: "برای نمونه x = ۳ را نگاه کن: یک x، دو y داریم (۴ و −۴)." },
      { text: "همین یک مثال کافی است: در تعریف تابع، هر x فقط یک y دارد؛ پس y تابع x نیست." },
      { text: "اسلایدر را بکش؛ برای هر x دو نقطه روی نمودار می‌بینی — همان دلیل رد تابع‌بودن." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      helpers.axes(-2, 7, -9, 9, 1, 2);
      var up = helpers.segment([-1, 0], [6, 7], "#2b5c59", 3.2);
      var down = helpers.segment([-1, 0], [6, -7], "#8a4f20", 3.2);
      up.setAttribute({ visible: true });
      down.setAttribute({ visible: true });
      var start = helpers.point(-1, 0, "#241f1a");
      start.setAttribute({ visible: true });
      var upper = helpers.point(3, 4, "#2b5c59");
      var lower = helpers.point(3, -4, "#8a4f20");
      var tie = helpers.segment([3, -4], [3, 4], "#b7791f", 1.6, true);
      var tieLabel = helpers.label(3.9, 0, "یک x ، دو y", "#b7791f", 13, "left");
      var domainLabel = helpers.label(-1.9, 7.6, "دامنه: x ≥ −۱", "#2b5c59", 13, "left");
      var verdict = helpers.label(-1.9, 6.2, "y = ±(x+1) ⇒ تابع نیست", "#c0392b", 15, "left");

      return {
        onSlider: function (state) {
          var x = state.value;
          upper.moveTo([x, x + 1]);
          lower.moveTo([x, -(x + 1)]);
          tie.setFirstPoint([x, -(x + 1)]);
          tie.setSecondPoint([x, x + 1]);
          tieLabel.moveTo([Math.min(x + 0.9, 6.4), 0]);
          tieLabel.setText("x = " + window.Hesaban1Stage.toFa(x) + " : y = " + window.Hesaban1Stage.toFa(x + 1) + " و " + window.Hesaban1Stage.toFa(-(x + 1)));
        },
        paint: function (state) {
          var step = state.step;
          h.show([domainLabel], step >= 2);
          h.show([upper, lower, tie, tieLabel], step >= 3);
          h.show([verdict], step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
