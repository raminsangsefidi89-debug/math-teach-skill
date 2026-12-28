/* الگوها و روندها در جدول تناوبی — شیمی ۲، فصل ۱ (۱-۲) */
window.initCustomMathGraph = function (board) {
  "use strict";

  function rect(b, x1, y1, x2, y2, color, opacity) {
    var p = b.create("polygon", [[x1, y1], [x2, y1], [x2, y2], [x1, y2]], {
      fixed: true, highlight: false, withLines: true, visible: false,
      fillColor: color, fillOpacity: opacity == null ? 0.18 : opacity,
      strokeColor: color, strokeWidth: 1.2, vertices: { visible: false }
    });
    for (var i = 0; i < p.vertices.length; i++) p.vertices[i].setAttribute({ visible: false });
    return p;
  }

  function family(g) {
    if (g === 1) return "فلزهای قلیایی (گروه ۱)";
    if (g === 2) return "فلزهای قلیایی خاکی (گروه ۲)";
    if (g >= 3 && g <= 12) return "فلزهای واسطه — دستهٔ d";
    if (g === 17) return "هالوژن‌ها (گروه ۱۷)";
    if (g === 18) return "گازهای نجیب (گروه ۱۸)";
    return "عنصرهای اصلی";
  }

  var cfg = {
    hook: "chem11trends",
    slider: {
      id: "g", out: "gval", min: 1, max: 18, start: 1,
      format: function (v) { return "گروه " + window.Hesaban1Stage.toFa(v); }
    },
    steps: [
      { text: "جدول تناوبی ۱۸ ستون (گروه) و ۷ سطر (تناوب) دارد؛ عنصرها با عدد اتمی چیده شده‌اند." },
      { text: "عنصرهای یک گروه خواص شیمیایی مشابه دارند، چون تعداد الکترون ظرفیتشان یکسان است." },
      { text: "خصلت فلزی از راست به چپ و از بالا به پایین بیشتر می‌شود؛ نافلزی برعکس." },
      { text: "استثنای مهم: هیدروژن در گروه ۱ است، ولی نافلز است." },
      { text: "گازهای نجیب لایهٔ ظرفیت کامل دارند و به همین دلیل واکنش‌پذیری بسیار کمی دارند." },
      { text: "اسلایدر را بکش و گروه‌ها را یکی‌یکی ببین؛ نام خانواده و ویژگی هر گروه نوشته می‌شود." }
    ],
    scene: function (b, h) {
      var G = 18, cw = 0.6, x0 = -5.22, y0 = 2.3, rh = 0.72;
      var cells = [], i, p;
      var band = rect(b, x0 - 0.28, y0 + 0.34, x0 + 0.28, y0 - 3 * rh - 0.34, "#b7791f", 0.22);

      for (i = 0; i < G; i++) {
        var x = x0 + cw * i;
        for (p = 0; p < 4; p++) {
          cells.push(h.point(x, y0 - rh * p, (i === 0 || i === 1 || i >= 12) ? "#2b5c59" : "#8a4f20"));
        }
        cells.push(h.label(x, y0 + 0.55, window.Hesaban1Stage.toFa(i + 1), "#8a8175", 10));
      }
      for (p = 0; p < 4; p++) {
        cells.push(h.label(-5.75, y0 - rh * p, window.Hesaban1Stage.toFa(p + 1), "#8a8175", 11));
      }

      var title = h.label(0, -0.35, "", "#241f1a", 15);
      var note = h.label(0, -0.95, "", "#8a4f20", 12);
      var arrowH = h.arrow([4.6, -1.8], [-4.6, -1.8], "#2b5c59");
      var arrowV = h.arrow([5.1, 2.8], [5.1, -0.4], "#2b5c59");
      var trendText = h.label(0, -1.5, "خصلت فلزی در این جهت زیاد می‌شود", "#2b5c59", 11);
      var trendText2 = h.label(4.2, -2.35, "نافلزتر", "#b7791f", 11);
      var verdict = h.label(-4.3, -2.35, "فلزی‌تر", "#2b5c59", 11);

      function apply(state) {
          var g = Math.round(state.value);
          band.setAttribute({ visible: true });
          var left = x0 + cw * (g - 1) - 0.28;
          band.vertices[0].moveTo([left, y0 + 0.34]);
          band.vertices[1].moveTo([left + 0.56, y0 + 0.34]);
          band.vertices[2].moveTo([left + 0.56, y0 - 3 * rh - 0.34]);
          band.vertices[3].moveTo([left, y0 - 3 * rh - 0.34]);
          title.setText("گروه " + window.Hesaban1Stage.toFa(g) + " — " + family(g));
          if (g === 1) note.setText("به‌جز هیدروژن، همه فلزند و یک الکترون ظرفیت دارند");
          else if (g === 18) note.setText("لایهٔ ظرفیت کامل؛ واکنش‌پذیری بسیار کم");
          else if (g === 17) note.setText("هفت الکترون ظرفیت؛ نافلز واکنش‌پذیر");
          else if (g >= 3 && g <= 12) note.setText("فلزهای واسطه؛ ترکیب‌های رنگی و کاتالیزگر");
          else note.setText("الکترون ظرفیت = شمارهٔ گروه");
          b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show(cells, state.step >= 0);
          h.show([title], state.step >= 1);
          h.show([note], state.step >= 1);
          h.show([arrowH, arrowV, trendText, trendText2, verdict], state.step >= 2);
          band.setAttribute({ visible: state.step >= 1 });
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
