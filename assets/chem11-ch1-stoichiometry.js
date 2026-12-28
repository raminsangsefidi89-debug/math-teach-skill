/* استوکیومتری واکنش‌ها — شیمی ۲، فصل ۱ (۱-۶) */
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

  var cfg = {
    hook: "chem11stoich",
    slider: {
      id: "n", out: "nval", min: 1, max: 10, start: 2,
      format: function (v) { return "متان: " + window.Hesaban1Stage.toFaDecimal(v / 10) + " مول"; }
    },
    steps: [
      { text: "معادله باید موازنه باشد: CH4 + 2 O2 → CO2 + 2 H2O." },
      { text: "جرم را به مول تبدیل می‌کنیم: n = m / M؛ جرم مولی متان ۱۶ و آب ۱۸ است." },
      { text: "نسبت ضرایب، نسبت مول‌ها را می‌دهد: هر ۱ مول متان، ۲ مول آب می‌سازد." },
      { text: "در پایان مول فرآورده را به جرم برمی‌گردانیم: m = n × M." },
      { text: "در گازها می‌توان از حجم کمک گرفت: هر مول گاز در STP برابر ۲۲٫۴ لیتر است." },
      { text: "اسلایدر را بکش؛ مقدار متان عوض می‌شود و همهٔ عددها با هم به‌روز می‌شوند." }
    ],
    scene: function (b, h) {
      var eq = h.label(0, 2.75, "CH₄ + 2 O₂  →  CO₂ + 2 H₂O", "#241f1a", 16);

      var boxA = rect(b, -5.6, -0.5, -1.9, 1.0, "#8a4f20", 0.18);
      var boxB = rect(b, -1.55, -0.5, 1.9, 1.0, "#2b5c59", 0.18);
      var boxC = rect(b, 2.25, -0.5, 5.6, 1.0, "#b7791f", 0.18);
      var a1 = h.arrow([-1.8, 0.25], [-1.6, 0.25], "#8a8175");
      var a2 = h.arrow([2.0, 0.25], [2.2, 0.25], "#8a8175");

      var tA1 = h.label(-3.75, 0.72, "جرم متان", "#241f1a", 12);
      var tA2 = h.label(-3.75, 0.18, "", "#8a4f20", 15);
      var tB1 = h.label(0.15, 0.72, "مول متان", "#241f1a", 12);
      var tB2 = h.label(0.15, 0.18, "", "#2b5c59", 15);
      var tC1 = h.label(3.9, 0.72, "آب تولیدشده", "#241f1a", 12);
      var tC2 = h.label(3.9, 0.18, "", "#b7791f", 15);

      var steps = h.label(0, 1.65, "مسیر سه‌گامی: جرم ← مول ← نسبت مولی ← جرم", "#8a8175", 11);
      var barLabel = h.label(-5.6, -1.1, "جرم آب (گرم)", "#8a8175", 11, "left");
      var barBack = rect(b, -5.4, -1.75, 5.4, -1.25, "#e3dbcd", 0.8);
      var barFill = rect(b, -3.6, -1.75, -3.55, -1.25, "#b7791f", 0.9);
      var verdict = h.label(0, -2.5, "", "#241f1a", 12);

      function apply(state) {
          var mol = Math.max(1, Math.min(10, Math.round(state.value))) / 10;
          var massCH4 = 16 * mol;
          var waterMol = 2 * mol;
          var waterMass = 18 * waterMol;
          tA2.setText(window.Hesaban1Stage.toFaDecimal(massCH4) + " گرم");
          tB2.setText(window.Hesaban1Stage.toFaDecimal(mol) + " مول");
          tC2.setText(window.Hesaban1Stage.toFaDecimal(waterMass) + " گرم");
          var w = 11 * (waterMass / 36);
          barFill.vertices[1].moveTo([-5.4 + w, -1.75]);
          barFill.vertices[2].moveTo([-5.4 + w, -1.25]);
          verdict.setText("CO₂: " + window.Hesaban1Stage.toFaDecimal(mol) + " مول و H₂O: " +
            window.Hesaban1Stage.toFaDecimal(waterMol) + " مول");
          b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show([eq], state.step >= 0);
          h.show([boxA, tA1, tA2], state.step >= 1);
          h.show([a1, boxB, tB1, tB2], state.step >= 2);
          h.show([a2, boxC, tC1, tC2], state.step >= 3);
          h.show([steps], state.step >= 3);
          h.show([barBack, barFill, barLabel, verdict], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
