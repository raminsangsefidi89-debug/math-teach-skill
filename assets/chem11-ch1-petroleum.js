/* نفت، سوخت‌ها و جمع‌بندی فصل — شیمی ۲، فصل ۱ (۱-۹) */
window.initCustomMathGraph = function (board) {
  "use strict";

  var CUTS = [
    { fa: "گاز مایع", carbon: "C1–C4", range: "زیر ۲۰ درجه", use: "سوخت خانگی و خوراک پتروشیمی", y: 2.4, color: "#1f6fd0" },
    { fa: "بنزین", carbon: "C5–C10", range: "۴۰ تا ۲۰۰ درجه", use: "سوخت خودرو", y: 1.5, color: "#2b5c59" },
    { fa: "نفت سفید", carbon: "C10–C14", range: "۱۸۰ تا ۲۵۰ درجه", use: "سوخت جت و چراغ", y: 0.6, color: "#8a4f20" },
    { fa: "گازوئیل", carbon: "C14–C20", range: "۲۵۰ تا ۳۵۰ درجه", use: "خودروهای سنگین و کشاورزی", y: -0.3, color: "#b7791f" },
    { fa: "نفت کوره و روغن", carbon: "C20–C40", range: "بالای ۳۵۰ درجه", use: "سوخت صنعتی و روان‌ساز", y: -1.2, color: "#6a5acd" },
    { fa: "قیر", carbon: "بالای C40", range: "باقی‌ماندهٔ برج", use: "آسفالت و عایق‌کاری", y: -2.1, color: "#241f1a" }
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
    hook: "chem11petro",
    slider: {
      id: "f", out: "fval", min: 0, max: 5, start: 0,
      format: function (v) {
        var c = CUTS[Math.max(0, Math.min(5, Math.round(v)))];
        return c ? c.fa : "";
      }
    },
    steps: [
      { text: "نفت خام مخلوطی از هیدروکربن‌ها است و نقطهٔ جوش اجزایش با هم فرق دارد." },
      { text: "در برج تقطیر، جزءهای سبک‌تر در بالا و سنگین‌ترها در پایین جدا می‌شوند." },
      { text: "این جداسازی فیزیکی است؛ هیچ پیوندی شکسته نمی‌شود." },
      { text: "کراکینگ، برخلاف تقطیر، فرایندی شیمیایی است و زنجیره‌های بلند را می‌شکند." },
      { text: "سوختن ناقص، مونوکسید کربن و سوختن نفت گوگرددار، گوگرد دی‌اکسید می‌دهد." },
      { text: "اسلایدر را بکش و برش‌های برج را از بالا به پایین ببین؛ کاربرد هر برش نوشته می‌شود." }
    ],
    scene: function (b, h) {
      var tower = rect(b, -1.4, -2.7, 1.6, 2.85, "#e3dbcd", 0.55);
      var trays = [], names = [], i;
      for (i = 0; i < CUTS.length; i++) {
        trays.push(h.segment([-1.4, CUTS[i].y], [1.6, CUTS[i].y], "#8a8175", 1.6));
        names.push(h.label(1.9, CUTS[i].y, CUTS[i].fa, "#241f1a", 11, "left"));
      }
      var feed = h.label(0, 3.1, "برج تقطیر نفت خام", "#241f1a", 15);
      var up = h.arrow([0.05, 2.85], [0.05, 3.0], "#8a8175");
      var detail = h.label(-2.1, 0.9, "", "#241f1a", 12, "right");
      var detail2 = h.label(-2.1, 0.4, "", "#8a4f20", 12, "right");
      var detail3 = h.label(-2.1, -0.1, "", "#2b5c59", 12, "right");
      var note = h.label(0, -3.05, "هرچه پایین‌تر، مولکول سنگین‌تر و نقطهٔ جوش بالاتر", "#b7791f", 11);
      var halo = h.point(0, CUTS[0].y, "#c0392b");

      function apply(state) {
        var k = Math.max(0, Math.min(5, Math.round(state.value)));
        var c = CUTS[k];
        for (var j = 0; j < CUTS.length; j++) {
          names[j].setAttribute({ strokeColor: j === k ? "#c0392b" : "#241f1a" });
          names[j].setAttribute({ fontSize: j === k ? 13 : 11 });
        }
        halo.moveTo([-0.2, c.y]);
        halo.setAttribute({ fillColor: c.color, size: 6 });
        detail.setText(c.fa + " (" + c.carbon + ")");
        detail2.setText("محدودهٔ جوش: " + c.range);
        detail3.setText("کاربرد: " + c.use);
        b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show([tower, feed, up, halo], state.step >= 0);
          h.show(trays.concat(names), state.step >= 1);
          h.show([detail, detail2, detail3], state.step >= 1);
          h.show([note], state.step >= 2);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
