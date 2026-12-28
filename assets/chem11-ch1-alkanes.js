/* نفت و آلکان‌ها — شیمی ۲، فصل ۱ (۱-۷ و ۱-۸) */
window.initCustomMathGraph = function (board) {
  "use strict";

  var NAMES = ["متان", "اتان", "پروپان", "بوتان", "پنتان", "هگزان", "هپتان", "اکتان"];
  var BOIL = ["−۱۶۲", "−۸۹", "−۴۲", "−۰٫۵", "۳۶", "۶۹", "۹۸", "۱۲۶"];

  var cfg = {
    hook: "chem11alkanes",
    slider: {
      id: "c", out: "cval", min: 1, max: 8, start: 4,
      format: function (v) {
        var n = Math.max(1, Math.min(8, Math.round(v)));
        return NAMES[n - 1] + " — " + window.Hesaban1Stage.toFa(n) + " کربن";
      }
    },
    steps: [
      { text: "آلکان‌ها هیدروکربن‌های سیرشده با پیوند یگانه‌اند و فرمول عمومی‌شان CnH2n+2 است." },
      { text: "نام‌گذاری با تعداد کربن است: مت، ات، پروپ، بوت، پنت، هگزان، هپتان، اکتان." },
      { text: "با افزایش تعداد کربن، نیروی بین‌مولکولی و نقطهٔ جوش زیاد می‌شود." },
      { text: "زنجیرهٔ راست و شاخه‌دار با فرمول یکسان، ایزومر نامیده می‌شوند." },
      { text: "سوختن کامل: CnH2n+2 + (3n+1)/2 O2 → n CO2 + (n+1) H2O." },
      { text: "اسلایدر را بکش؛ زنجیرهٔ کربنی رشد می‌کند و فرمول و نقطهٔ جوش عوض می‌شود." }
    ],
    scene: function (b, h) {
      var i, pts = [], bonds = [], labels = [];
      for (i = 0; i < 8; i++) {
        var x = -4.6 + 1.3 * i;
        var y = (i % 2 === 0) ? 0.55 : -0.55;
        pts.push(h.point(x, y, "#241f1a"));
        labels.push(h.label(x, y + (y > 0 ? 0.42 : -0.42), "C", "#241f1a", 12));
        if (i > 0) {
          var px = -4.6 + 1.3 * (i - 1);
          var py = ((i - 1) % 2 === 0) ? 0.55 : -0.55;
          bonds.push(h.segment([px, py], [x, y], "#2b5c59", 3));
        }
      }
      var formula = h.label(0, 2.5, "", "#241f1a", 17);
      var nameTxt = h.label(0, 1.85, "", "#8a4f20", 13);
      var boilTxt = h.label(0, -2.0, "", "#2b5c59", 12);
      var hTxt = h.label(0, -2.6, "", "#8a8175", 11);
      var burnTxt = h.label(0, -3.1, "", "#241f1a", 11);
      var legend = h.label(0, 3.05, "زنجیرهٔ کربنی آلکان", "#241f1a", 15);

      function apply(state) {
          var n = Math.max(1, Math.min(8, Math.round(state.value)));
          for (var k = 0; k < 8; k++) {
            pts[k].setAttribute({ visible: k < n });
            labels[k].setAttribute({ visible: k < n });
            if (k > 0) bonds[k - 1].setAttribute({ visible: k < n });
          }
          formula.setText("C" + window.Hesaban1Stage.toFa(n) + "H" + window.Hesaban1Stage.toFa(2 * n + 2));
          nameTxt.setText(NAMES[n - 1] + " — فرمول عمومی CnH2n+2");
          boilTxt.setText("نقطهٔ جوش: " + BOIL[n - 1] + " درجهٔ سلسیوس");
          hTxt.setText("تعداد اتم هیدروژن: " + window.Hesaban1Stage.toFa(2 * n + 2));
          var o2 = (3 * n + 1) / 2;
          burnTxt.setText("سوختن: " + window.Hesaban1Stage.toFa(n) + " CO₂ و " +
            window.Hesaban1Stage.toFa(n + 1) + " H₂O با " +
            window.Hesaban1Stage.toFaDecimal(o2) + " مول O₂");
          b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show([legend], state.step >= 0);
          h.show([formula], state.step >= 1);
          h.show([nameTxt], state.step >= 1);
          h.show([boilTxt, hTxt], state.step >= 2);
          h.show([burnTxt], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
