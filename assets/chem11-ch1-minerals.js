/* عنصرها در طبیعت: کانی‌ها و استخراج — شیمی ۲، فصل ۱ (۱-۵) */
window.initCustomMathGraph = function (board) {
  "use strict";

  var ORES = [
    { fa: "هماتیت", formula: "Fe2O3", metal: "آهن", percent: 70, method: "احیای اکسید با کک در کوره", color: "#8a4f20" },
    { fa: "مگنتیت", formula: "Fe3O4", metal: "آهن", percent: 72, method: "احیای اکسید با کک در کوره", color: "#2b5c59" },
    { fa: "بوکسیت", formula: "Al2O3·nH2O", metal: "آلومینیم", percent: 53, method: "الکترولیز آلومینای خالص", color: "#6a5acd" },
    { fa: "کلسیت", formula: "CaCO3", metal: "کلسیم", percent: 40, method: "تجزیهٔ گرمایی و سپس واکنش با آب", color: "#b7791f" },
    { fa: "هالیت", formula: "NaCl", metal: "سدیم", percent: 39, method: "الکترولیز نمک مذاب", color: "#1f6fd0" }
  ];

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
    hook: "chem11minerals",
    slider: {
      id: "o", out: "oval", min: 0, max: 4, start: 0,
      format: function (v) {
        var o = ORES[Math.max(0, Math.min(4, Math.round(v)))];
        return o ? o.fa : "";
      }
    },
    steps: [
      { text: "فلزهای فعال در طبیعت به شکل ترکیب یافت می‌شوند؛ طلا و پلاتین به شکل آزاد." },
      { text: "کانی، مادهٔ طبیعی با ترکیب نسبتاً ثابت است؛ سنگ معدن، کانیِ قابل استخراج اقتصادی." },
      { text: "برای فلزهای بسیار فعال مثل سدیم و آلومینیم، تنها راه الکترولیز است." },
      { text: "برای فلزهای میانی مثل آهن، احیای اکسید با کک کافی است." },
      { text: "درصد جرمی فلز در کانی را با جرم مولی حساب می‌کنیم." },
      { text: "اسلایدر را بکش و کانی‌ها را ببین؛ فرمول، درصد فلز و روش استخراج نوشته می‌شود." }
    ],
    scene: function (b, h) {
      var title = h.label(0, 3.0, "از سنگ معدن تا فلز", "#241f1a", 15);
      var nameTxt = h.label(-5.3, 1.9, "", "#241f1a", 17, "left");
      var formulaTxt = h.label(-5.3, 1.0, "", "#8a4f20", 14, "left");
      var methodTxt = h.label(-5.3, 0.1, "", "#241f1a", 12, "left");
      var percentTxt = h.label(5.3, 1.9, "", "#2b5c59", 15, "right");
      var barBack = rect(b, 0.4, -1.15, 5.3, -0.55, "#e3dbcd", 0.9);
      var barFill = rect(b, 0.4, -1.15, 2.0, -0.55, "#8a4f20", 0.9);
      var barLabel = h.label(-0.2, -0.85, "درصد جرمی فلز", "#8a8175", 11, "right");

      var boxOre = rect(b, -5.4, -2.9, -1.9, -1.9, "#b7791f", 0.2);
      var boxPurify = rect(b, -1.6, -2.9, 1.9, -1.9, "#2b5c59", 0.2);
      var boxMetal = rect(b, 2.2, -2.9, 5.4, -1.9, "#8a4f20", 0.2);
      var tOre = h.label(-3.65, -2.4, "سنگ معدن", "#241f1a", 12);
      var tPurify = h.label(0.15, -2.4, "تغلیظ و آماده‌سازی", "#241f1a", 12);
      var tMetal = h.label(3.8, -2.4, "فلز خالص", "#241f1a", 12);
      var a1 = h.arrow([-1.85, -2.4], [-1.65, -2.4], "#8a8175");
      var a2 = h.arrow([1.95, -2.4], [2.15, -2.4], "#8a8175");

      function apply(state) {
          var o = ORES[Math.max(0, Math.min(4, Math.round(state.value)))];
          nameTxt.setText(o.fa + " — " + o.metal);
          formulaTxt.setText("فرمول: " + o.formula);
          methodTxt.setText("روش استخراج: " + o.method);
          percentTxt.setText("درصد جرمی " + o.metal + ": " + window.Hesaban1Stage.toFa(o.percent) + "٪");
          barFill.vertices[1].moveTo([0.4 + 4.9 * o.percent / 100, -1.15]);
          barFill.vertices[2].moveTo([0.4 + 4.9 * o.percent / 100, -0.55]);
          barFill.setAttribute({ fillColor: o.color, strokeColor: o.color });
          b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show([title], state.step >= 0);
          h.show([nameTxt, formulaTxt], state.step >= 1);
          h.show([methodTxt], state.step >= 2);
          h.show([barBack, barFill, barLabel, percentTxt], state.step >= 4);
          h.show([boxOre, boxPurify, boxMetal, tOre, tPurify, tMetal, a1, a2], state.step >= 2);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
