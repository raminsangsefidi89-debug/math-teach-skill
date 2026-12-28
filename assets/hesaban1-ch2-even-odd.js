/* توابع زوج و فرد */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2even",
    slider: { id: "x", out: "xval", min: 10, max: 20, start: 15,
      format: function (v) { return "x = " + window.Hesaban1Stage.toFaDecimal(v / 10); } },
    steps: [
      { text: "تابع زوج: f(−x) = f(x)؛ نمودارش نسبت به محور y متقارن است." },
      { text: "تابع فرد: g(−x) = −g(x)؛ نمودارش نسبت به مبدأ متقارن است." },
      { text: "برای f(x) = x²−۳: جای x را با −x عوض می‌کنیم و همان می‌شود؛ پس زوج است." },
      { text: "برای g(x) = x³−x: همهٔ جمله‌ها توان فرد دارند؛ پس فرد است." },
      { text: "بعضی توابع هیچ‌کدام نیستند؛ مثل x²+x که نه زوج است نه فرد." },
      { text: "اسلایدر را بکش و تقارن دو نمودار را در دو طرف محور ببین." }
    ],
    scene: function (b, h) {
      h.axes(-3, 3, -6, 8, 1, 2);
      var even = h.curve(function (x) { return x * x - 3; }, "#2b5c59", 3);
      var odd = h.curve(function (x) { return x * x * x - x; }, "#b7791f", 3);
      even.setAttribute({ visible: true }); odd.setAttribute({ visible: true });
      var pE = h.point(1.5, -0.75, "#2b5c59");
      var pEm = h.point(-1.5, -0.75, "#2b5c59");
      var pO = h.point(1.5, 1.875, "#b7791f");
      var pOm = h.point(-1.5, -1.875, "#b7791f");
      var tieE = h.dashed([-1.5, -0.75], [1.5, -0.75], "#a7c4bf");
      var tieO = h.dashed([-1.5, -1.875], [1.5, 1.875], "#e3c9a8");
      var labE = h.label(0.1, 7.2, "f(x) = x² − ۳ : زوج", "#2b5c59", 13, "left");
      var labO = h.label(0.1, 6.2, "g(x) = x³ − x : فرد", "#8a4f20", 13, "left");
      return {
        onSlider: function (state) {
          var x = state.value / 10;
          pE.moveTo([x, x * x - 3]); pEm.moveTo([-x, x * x - 3]);
          pO.moveTo([x, x * x * x - x]); pOm.moveTo([-x, -(x * x * x - x)]);
          tieE.setFirstPoint([-x, x * x - 3]); tieE.setSecondPoint([x, x * x - 3]);
          tieO.setFirstPoint([-x, -(x * x * x - x)]); tieO.setSecondPoint([x, x * x * x - x]);
        },
        paint: function (state) {
          h.show([pE, pEm, pO, pOm, tieE, tieO], state.step >= 1);
          h.show([labE], state.step >= 2);
          h.show([labO], state.step >= 3);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
