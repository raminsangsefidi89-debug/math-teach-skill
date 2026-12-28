/* درصد خلوص و بازده درصدی — شیمی ۲، فصل ۱ */
window.initCustomMathGraph = function (board) {
  "use strict";

  function rect(b, x1, y1, x2, y2, color, opacity) {
    var p = b.create("polygon", [[x1, y1], [x2, y1], [x2, y2], [x1, y2]], {
      fixed: true, highlight: false, withLines: true, visible: false,
      fillColor: color, fillOpacity: opacity == null ? 0.16 : opacity,
      strokeColor: color, strokeWidth: 1.2, vertices: { visible: false }
    });
    for (var i = 0; i < p.vertices.length; i++) p.vertices[i].setAttribute({ visible: false });
    return p;
  }

  /* دادهٔ ثابت مثال: نمونهٔ ۲۰ گرمی سنگ آهک با خلوص ۹۰٪ */
  var SAMPLE = 20, PURITY = 90, THEO = 10.08;

  var cfg = {
    hook: "chem11purity",
    slider: {
      id: "y", out: "yval", min: 0, max: 100, start: 80,
      format: function (v) { return "بازده " + window.Hesaban1Stage.toFa(Math.round(v)) + "٪"; }
    },
    steps: [
      { text: "نمونهٔ سنگ آهک ناخالص است؛ درصد خلوص، سهم مادهٔ خالص را می‌گوید." },
      { text: "جرم خالص: ۲۰ گرم × ۹۰٪ = ۱۸ گرم کربنات کلسیم." },
      { text: "با جرم مولی ۱۰۰، مول برابر ۰٫۱۸؛ پس جرم نظری CaO برابر ۱۰٫۰۸ گرم است." },
      { text: "بازده عملی همان چیزی است که در آزمایش به‌دست می‌آید و از نظری کمتر است." },
      { text: "بازده درصدی = جرم عملی ÷ جرم نظری × ۱۰۰." },
      { text: "اسلایدر را بکش؛ بازده عملی عوض می‌شود و درصد بازده محاسبه می‌شود." }
    ],
    scene: function (b, h) {
      var title = h.label(0, 3.0, "نمونهٔ ۲۰ گرمی سنگ آهک با خلوص ۹۰٪", "#241f1a", 15);

      var boxA = rect(b, -5.6, 0.6, -2.2, 1.9, "#b7791f", 0.18);
      var boxB = rect(b, -1.9, 0.6, 1.5, 1.9, "#2b5c59", 0.18);
      var boxC = rect(b, 1.8, 0.6, 5.6, 1.9, "#8a4f20", 0.18);
      var a1 = h.arrow([-2.1, 1.25], [-1.95, 1.25], "#8a8175");
      var a2 = h.arrow([1.6, 1.25], [1.75, 1.25], "#8a8175");

      var tA1 = h.label(-3.9, 1.55, "جرم نمونه", "#241f1a", 11);
      var tA2 = h.label(-3.9, 1.0, window.Hesaban1Stage.toFa(SAMPLE) + " گرم", "#b7791f", 14);
      var tB1 = h.label(-0.2, 1.55, "جرم خالص", "#241f1a", 11);
      var tB2 = h.label(-0.2, 1.0, window.Hesaban1Stage.toFa(SAMPLE * PURITY / 100) + " گرم", "#2b5c59", 14);
      var tC1 = h.label(3.7, 1.55, "جرم نظری CaO", "#241f1a", 11);
      var tC2 = h.label(3.7, 1.0, window.Hesaban1Stage.toFaDecimal(THEO) + " گرم", "#8a4f20", 14);

      var theoLabel = h.label(-5.6, -0.1, "نظری (۱۰٫۰۸ گرم)", "#8a8175", 11, "left");
      var theoBar = rect(b, -5.6, -1.0, 2.4, -0.45, "#e3dbcd", 0.9);
      var realLabel = h.label(-5.6, -1.5, "عملی", "#8a8175", 11, "left");
      var realBar = rect(b, -3.4, -2.4, -3.35, -1.85, "#2b5c59", 0.9);

      var yieldTxt = h.label(3.4, -1.0, "", "#2b5c59", 15, "right");
      var realMassTxt = h.label(3.4, -1.6, "", "#241f1a", 12, "right");
      var verdict = h.label(0, -3.0, "خلوص در آغاز مسئله، بازده در پایان آن اعمال می‌شود", "#b7791f", 11);

      function apply(state) {
          var y = Math.max(0, Math.min(100, Math.round(state.value)));
          var real = THEO * y / 100;
          var w = 8 * y / 100;
          realBar.vertices[1].moveTo([-5.6 + w, -2.4]);
          realBar.vertices[2].moveTo([-5.6 + w, -1.85]);
          yieldTxt.setText("بازده: " + window.Hesaban1Stage.toFa(y) + "٪");
          realMassTxt.setText("جرم عملی: " + window.Hesaban1Stage.toFaDecimal(real) + " گرم");
          b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show([title], state.step >= 0);
          h.show([boxA, tA1, tA2], state.step >= 1);
          h.show([a1, boxB, tB1, tB2], state.step >= 1);
          h.show([a2, boxC, tC1, tC2], state.step >= 2);
          h.show([theoBar, theoLabel], state.step >= 2);
          h.show([realBar, realLabel], state.step >= 3);
          h.show([yieldTxt, realMassTxt], state.step >= 4);
          h.show([verdict], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
