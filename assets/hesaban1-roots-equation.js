/* تشکیل معادله از ریشه‌ها — تمرین وارونِ سؤال ۱-الف امتحان نهایی حسابان ۱، خرداد ۱۴۰۳
   ریشه‌های ۲ و −۳ → S = −۱ و P = −۶ → x² + x − 6 = 0 */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "rootseq",
    slider: {
      id: "x2", out: "x2val", min: 0, max: 5, start: 2,
      format: function (value) { return "ریشهٔ دوم = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "ریشه‌ها را داریم و معادله را نمی‌دانیم: دقیقاً برعکس سؤال ویتا." },
      { text: "مجموع ریشه‌ها: S = ۲ + (−۳) = −۱." },
      { text: "حاصل‌ضرب ریشه‌ها: P = ۲ × (−۳) = −۶." },
      { text: "الگو: x² − Sx + P = 0 ؛ با S = −۱ و P = −۶ می‌شود x² + x − 6 = 0." },
      { text: "بررسی: (x − ۲)(x + ۳) همان x² + x − 6 است؛ نمودار هم در ۲ و −۳ محور را قطع می‌کند." },
      { text: "ریشهٔ دوم را با اسلایدر عوض کن؛ S و P و خود معادله بلافاصله تغییر می‌کنند." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      var X1 = -3, X2 = 2;
      helpers.axes(-6, 5, -10, 8, 1, 2);
      var curve = helpers.curve(function (x) { return (x - X1) * (x - X2); }, "#2b5c59", 3.2);
      curve.setAttribute({ visible: true });
      var p1 = helpers.point(X1, 0, "#b7791f");
      var p2 = helpers.point(X2, 0, "#b7791f");
      p1.setAttribute({ visible: true });
      p2.setAttribute({ visible: true });
      var sLabel = helpers.label(-5.6, 6.6, "S = −۱", "#8a4f20", 15, "left");
      var plabel = helpers.label(-5.6, 5.2, "P = −۶", "#8a4f20", 15, "left");
      var eqLabel = helpers.label(-5.6, 3.6, "x² + x − 6 = 0", "#b7791f", 16, "left");

      function refresh() {
        var s = X1 + X2, p = X1 * X2;
        var f = window.Hesaban1Stage;
        sLabel.setText("S = " + f.toFa(s).replace("-", "−"));
        plabel.setText("P = " + f.toFa(p).replace("-", "−"));
        var bCoef = -s, cCoef = p;
        function term(value, letter, first) {
          if (value === 0) return "";
          var sign = value < 0 ? " − " : (first ? "" : " + ");
          var abs = Math.abs(value);
          var body = letter ? (abs === 1 ? letter : f.toFa(abs) + letter) : f.toFa(abs);
          return sign + body;
        }
        eqLabel.setText("x²" + term(bCoef, "x", false) + term(cCoef, "", false) + " = ۰");
        p1.moveTo([X1, 0]);
        p2.moveTo([X2, 0]);
      }

      return {
        onSlider: function (state) { X2 = state.value; refresh(); },
        paint: function (state) {
          var step = state.step;
          h.show([sLabel], step >= 1);
          h.show([plabel], step >= 2);
          h.show([eqLabel], step >= 3);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
