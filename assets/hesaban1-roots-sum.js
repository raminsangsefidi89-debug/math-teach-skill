/* مجموع ریشه‌های معادلهٔ درجه دوم — امتحان نهایی حسابان ۱، خرداد ۱۴۰۳، سؤال ۱-الف
   معادله: 4x² − 3x − 7 = 0 — مجموع ریشه‌ها ۳/۴ و گزارهٔ آزمون نادرست است */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "rootssum",
    slider: {
      id: "a", out: "aval", min: 1, max: 6, start: 4,
      format: function (value) { return "a = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "معادلهٔ 4x² − 3x − 7 = 0 را می‌بینیم؛ برای مجموع ریشه‌ها لازم نیست حلش کنیم." },
      { text: "ضرایب را با علامت می‌نویسیم: a = ۴، b = −۳، c = −۷. علامت b مهم‌ترین بخش کار است." },
      { text: "فرمول ویتا: مجموع ریشه‌ها S = −b/a و حاصل‌ضرب P = c/a." },
      { text: "جای‌گذاری: S = −(−۳)/۴ = ۳/۴؛ پس مجموع ریشه‌ها مثبت است." },
      { text: "حاصل‌ضرب: P = −۷/۴؛ منفی، چون ریشه‌ها علامت مخالف دارند." },
      { text: "گزارهٔ آزمون «−۴/۳» را می‌گفت؛ جواب درست S = ۳/۴ است، پس گزاره نادرست است. اسلایدر a را بکش و اثرش را روی S ببین." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      var A = 4;
      helpers.axes(-3, 4, -14, 14, 1, 4);
      var curve = helpers.curve(function (x) { return A * x * x - 3 * x - 7; }, "#2b5c59", 3.2);
      curve.setAttribute({ visible: true });
      var coef = helpers.label(-2.8, 12.4, "a = ۴ ، b = −۳ ، c = −۷", "#8a4f20", 15, "left");
      var sumLine = helpers.label(-2.8, 10.4, "S = −b/a", "#2b5c59", 14, "left");
      var prodLine = helpers.label(-2.8, 8.8, "P = c/a", "#2b5c59", 14, "left");
      var answer = helpers.label(-2.8, 6.6, "S = ۳/۴ و P = −۷/۴", "#b7791f", 16, "left");
      var rootA = helpers.point(-1, 0, "#b7791f");
      var rootB = helpers.point(1.75, 0, "#b7791f");
      var rootText = helpers.label(2.2, -2.4, "ریشه‌ها: −۱ و ۷/۴", "#241f1a", 13, "middle");

      function refresh() {
        var disc = 9 + 28 * A;
        var r1 = (3 - Math.sqrt(disc)) / (2 * A);
        var r2 = (3 + Math.sqrt(disc)) / (2 * A);
        rootA.moveTo([r1, 0]);
        rootB.moveTo([r2, 0]);
        coef.setText("a = " + window.Hesaban1Stage.toFa(A) + " ، b = −۳ ، c = −۷");
        answer.setText("S = ۳/" + window.Hesaban1Stage.toFa(A) + " و P = −۷/" + window.Hesaban1Stage.toFa(A));
        rootText.setText("ریشه‌ها: " + window.Hesaban1Stage.toFaDecimal(r1) + " و " + window.Hesaban1Stage.toFaDecimal(r2));
      }

      return {
        onSlider: function (state) { A = state.value; refresh(); },
        paint: function (state) {
          var step = state.step;
          h.show([coef], step >= 1);
          h.show([sumLine], step >= 2);
          h.show([answer], step >= 3);
          h.show([prodLine], step >= 4);
          h.show([rootA, rootB], step >= 3);
          h.show([rootText], step >= 5);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
