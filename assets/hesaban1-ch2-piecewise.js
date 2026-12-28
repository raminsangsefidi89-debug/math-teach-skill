/* توابع چندضابطه‌ای — سؤال ۶ نهایی خرداد ۱۴۰۳ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2piece",
    slider: { id: "x", out: "xval", min: -2, max: 2, start: -1,
      format: function (v) { return "x = " + window.Hesaban1Stage.toFa(v); } },
    steps: [
      { text: "ضابطهٔ اول: f(x)=x+۲ برای −۲ ≤ x < ۰؛ یک پارهٔ خط با شیب ۱." },
      { text: "ضابطهٔ دوم: f(x)=[x] برای ۰ ≤ x < ۲؛ دو پلهٔ افقی به ارتفاع ۰ و ۱." },
      { text: "دامنه، اجتماع دو بازه است: [−۲،۰) ∪ [۰،۲) = [−۲،۲)." },
      { text: "در مرز صفر، سر پارهٔ خط توخالی و پلهٔ جزء صحیح توپر است." },
      { text: "برد هم از ارتفاع نمودار خوانده می‌شود: [۰،۲)." },
      { text: "اسلایدر را بکش و ببین در هر بازه کدام ضابطه فعال است." }
    ],
    scene: function (b, h) {
      h.axes(-2.4, 2.4, -0.6, 2.4, 0.5, 0.5);
      var line = h.segment([-2, 0], [0, 2], "#2b5c59", 3.2);
      var step1 = h.segment([0, 0], [1, 0], "#b7791f", 4);
      var step2 = h.segment([1, 1], [2, 1], "#b7791f", 4);
      var solid1 = h.point(-2, 0, "#2b5c59");
      var hollow1 = h.hollow(0, 2, "#2b5c59");
      var solid2 = h.point(0, 0, "#b7791f");
      var hollow2 = h.hollow(1, 0, "#b7791f");
      var solid3 = h.point(1, 1, "#b7791f");
      var hollow3 = h.hollow(2, 1, "#b7791f");
      var guide = h.dashed([-1, 0], [-1, 1], "#8a8175");
      var dot = h.point(-1, 1, "#c0392b");
      var valueLabel = h.label(-1.9, 2.1, "f(−۱) = ۱", "#c0392b", 13, "left");
      var domainLabel = h.label(-2.3, -0.4, "D = [−۲،۲) و R = [۰،۲)", "#8a4f20", 12, "left");
      return {
        onSlider: function (state) {
          var x = state.value;
          var y = x < 0 ? x + 2 : Math.floor(x);
          dot.moveTo([x, y]);
          guide.setFirstPoint([x, 0]); guide.setSecondPoint([x, y]);
          valueLabel.moveTo([-1.9, 2.1]);
          valueLabel.setText("f(" + window.Hesaban1Stage.toFa(x).replace("-", "−") + ") = " +
            window.Hesaban1Stage.toFa(y).replace("-", "−"));
        },
        paint: function (state) {
          var step = state.step;
          h.show([line, solid1, hollow1], step >= 0);
          h.show([step1, step2, solid2, solid3, hollow2, hollow3], step >= 1);
          h.show([domainLabel], step >= 4);
          h.show([guide, dot, valueLabel], step >= 5);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
