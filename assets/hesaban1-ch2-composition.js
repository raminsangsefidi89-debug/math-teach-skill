/* ترکیب توابع — سؤال ۸-ب نهایی خرداد ۱۴۰۳ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2comp",
    slider: { id: "i", out: "ival", min: 0, max: 2, start: 0,
      format: function (v) { return "زوج " + window.Hesaban1Stage.toFa(v + 1); } },
    steps: [
      { text: "در fog اول g عمل می‌کند: g(۲)=−۲، g(۱)=۷ و g(۳)=۰." },
      { text: "بعد خروجی به f داده می‌شود؛ f فقط در −۲ و ۲ و ۳ تعریف شده است." },
      { text: "f(−۲)=۳، پس زوج (۲،۳) ساخته می‌شود." },
      { text: "f(۷) و f(۰) تعریف نشده‌اند؛ آن دو مسیر حذف می‌شوند." },
      { text: "پس fog = {(۲،۳)} و دامنه‌اش زیرمجموعهٔ دامنهٔ g است." },
      { text: "دکمهٔ اسلایدر را جابه‌جا کن تا هر سه مسیر را یکی‌یکی ببینی." }
    ],
    scene: function (b, h) {
      h.axes(-1, 9, -3, 8, 1, 1);
      var xs = [1, 2, 3], gs = [7, -2, 0], fs = { "-2": 3, "2": 4, "3": 4 };
      var arrows = [], labels = [], done = [];
      for (var i = 0; i < xs.length; i++) {
        arrows.push(h.arrow([1, xs[i]], [4, gs[i]], "#8a8175"));
        var target = fs[String(gs[i])];
        var ok = target !== undefined;
        arrows.push(ok ? h.arrow([4, gs[i]], [7, target], "#2b5c59")
                       : h.dashed([4, gs[i]], [7, gs[i]], "#c0392b"));
        labels.push(h.label(0.6, xs[i], "x=" + window.Hesaban1Stage.toFa(xs[i]), "#241f1a", 12, "right"));
        labels.push(h.label(4, gs[i] + 0.45, "g=" + window.Hesaban1Stage.toFa(gs[i]).replace("-", "−"), "#8a4f20", 11, "middle"));
        done.push(ok);
        if (ok) labels.push(h.label(7.2, target, "f=" + window.Hesaban1Stage.toFa(target), "#2b5c59", 12, "left"));
        else labels.push(h.label(7.2, gs[i], "تعریف‌نشده", "#c0392b", 11, "left"));
      }
      h.show(labels, true);
      return {
        onSlider: function (state) {
          for (var i = 0; i < 3; i++) arrows[2 * i].setAttribute({ visible: i <= state.value });
          for (var j = 0; j < 3; j++) arrows[2 * j + 1].setAttribute({ visible: j <= state.value });
        },
        paint: function (state) {
          for (var i = 0; i < 3; i++) {
            arrows[2 * i].setAttribute({ visible: i <= (state.step >= 5 ? 2 : state.step) });
            arrows[2 * i + 1].setAttribute({ visible: i <= (state.step >= 5 ? 2 : state.step - 1) });
          }
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
