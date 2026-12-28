/* تبدیل نمودارها */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2trans",
    slider: { id: "k", out: "kval", min: -3, max: 3, start: 3,
      format: function (v) { return "k = " + window.Hesaban1Stage.toFa(v); } },
    steps: [
      { text: "از سهمی سادهٔ y = x² شروع می‌کنیم." },
      { text: "x−۱ داخل پرانتز، نمودار را یک واحد به راست می‌برد." },
      { text: "ضریب ۲ کشش عمودی می‌دهد و علامت منفی، بازتاب نسبت به محور x." },
      { text: "به‌علاوهٔ ۳ بیرون، کل نمودار را سه واحد بالا می‌برد." },
      { text: "رأس نهایی در (۱،۳) است و چون ضریب منفی است، سهمی رو به پایین است." },
      { text: "با اسلایدر مقدار k را عوض کن و ببین رأس چطور بالا و پایین می‌رود." }
    ],
    scene: function (b, h) {
      h.axes(-3, 4, -8, 8, 1, 2);
      var base = h.curve(function (x) { return x * x; }, "#a7c4bf", 2.4);
      base.setAttribute({ visible: true });
      var moved = h.curve(function (x) { return x * x - 0; }, "#2b5c59", 2);
      moved.setAttribute({ visible: false });
      var final = h.curve(function (x) { return -2 * (x - 1) * (x - 1) + 3; }, "#b7791f", 3.2);
      final.setAttribute({ visible: false });
      var vertex = h.point(1, 3, "#c0392b");
      var vertexLabel = h.label(1.2, 3.6, "رأس (۱،۳)", "#c0392b", 13, "left");
      return {
        onSlider: function () {},
        paint: function (state) {
          var step = state.step;
          moved.setAttribute({ visible: step >= 1 });
          h.show([final, vertex, vertexLabel], step >= 2);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
