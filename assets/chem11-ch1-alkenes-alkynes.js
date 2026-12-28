/* آلکن‌ها، آلکین‌ها و هیدروکربن‌های حلقوی — شیمی ۲، فصل ۱ (۱-۸) */
window.initCustomMathGraph = function (board) {
  "use strict";

  var NAMES = ["متان", "اتن", "پروپن", "بوتن", "پنتن", "هگزن"];

  var cfg = {
    hook: "chem11alkenes",
    slider: {
      id: "c", out: "cval", min: 1, max: 6, start: 2,
      format: function (v) {
        var n = Math.max(1, Math.min(6, Math.round(v)));
        return NAMES[n - 1];
      }
    },
    steps: [
      { text: "اگر بین دو کربن پیوند دوگانه باشد، هیدروکربن سیرنشده است: آلکن با فرمول CnH2n." },
      { text: "آلکین یک پیوند سه‌گانه دارد و فرمول عمومی‌اش CnH2n-2 است؛ ساده‌ترین آن اتین است." },
      { text: "واکنش مشخصهٔ سیرنشده‌ها افزایشی است: پیوند چندگانه باز می‌شود." },
      { text: "آزمون آب برم: رنگ نارنجی برم در حضور پیوند چندگانه می‌رود." },
      { text: "سیکلوآلکان‌ها هم CnH2n هستند، ولی حلقوی‌اند و آب برم را بی‌رنگ نمی‌کنند." },
      { text: "اسلایدر را بکش؛ زنجیرهٔ آلکن رشد می‌کند و فرمول عوض می‌شود." }
    ],
    scene: function (b, h) {
      /* جابه‌جایی دو سرِ پاره‌خط: در نسخهٔ vendor، setFirstPoint وجود ندارد و
         باید خودِ نقطه‌های سرِ خط را moveTo کرد. */
      function moveSeg(seg, a, b) {
        if (seg.point1 && typeof seg.point1.moveTo === "function") seg.point1.moveTo(a);
        if (seg.point2 && typeof seg.point2.moveTo === "function") seg.point2.moveTo(b);
        if (typeof seg.setFirstPoint === "function") {
          seg.setFirstPoint(a);
          seg.setSecondPoint(b);
        }
      }

      var i, k, pts = [], letters = [], bonds = [], extra = [];
      for (i = 0; i < 6; i++) {
        pts.push(h.point(0, 0, "#241f1a"));
        letters.push(h.label(0, 0, "C", "#241f1a", 12));
      }
      for (i = 0; i < 5; i++) {
        var group = [];
        for (k = 0; k < 3; k++) group.push(h.segment([0, 0], [0, 0], "#2b5c59", 3));
        bonds.push(group);
      }
      var formula = h.label(0, 2.6, "", "#241f1a", 17);
      var bondTxt = h.label(0, 1.95, "", "#8a4f20", 13);
      var bromine = h.label(0, -2.0, "آزمون آب برم: رنگ نارنجی برم می‌رود (واکنش افزایشی)", "#c0392b", 11);
      var compare = h.label(0, -2.65, "آلکان: یگانه، سیرشده — آلکن: دوگانه — آلکین: سه‌گانه", "#8a8175", 11);
      var legend = h.label(0, 3.05, "زنجیرهٔ کربنی آلکن", "#241f1a", 15);

      function bondsFor(n, bondIndex) {
        /* پیوند اول دوگانه، بقیه یگانه */
        if (bondIndex === 0 && n >= 2) return 2;
        return 1;
      }

      function apply(state) {
        var n = Math.max(1, Math.min(6, Math.round(state.value)));
        var span = Math.min(1.55, 9 / Math.max(2, n));
        var x0 = -span * (n - 1) / 2;
        for (var j = 0; j < 6; j++) {
          var x = x0 + span * j;
          var y = (j % 2 === 0) ? 0.45 : -0.45;
          pts[j].moveTo([x, y]);
          letters[j].moveTo([x, y + 0.45]);
          pts[j].setAttribute({ visible: j < n });
          letters[j].setAttribute({ visible: j < n });
        }
        for (var bi = 0; bi < 5; bi++) {
          var active = bi < n - 1;
          var count = active ? bondsFor(n, bi) : 0;
          for (var m = 0; m < 3; m++) {
            var seg = bonds[bi][m];
            if (!active || m >= count) { seg.setAttribute({ visible: false }); continue; }
            var xa = x0 + span * bi, ya = (bi % 2 === 0) ? 0.45 : -0.45;
            var xb = x0 + span * (bi + 1), yb = ((bi + 1) % 2 === 0) ? 0.45 : -0.45;
            var off = (count === 1) ? 0 : (m - (count - 1) / 2) * 0.11;
            moveSeg(seg, [xa, ya + off], [xb, yb + off]);
            seg.setAttribute({ visible: true });
          }
        }
        formula.setText("C" + window.Hesaban1Stage.toFa(n) + "H" + window.Hesaban1Stage.toFa(2 * n));
        if (n === 1) bondTxt.setText("متان: تنها پیوند یگانه دارد و سیرشده است");
        else bondTxt.setText(NAMES[n - 1] + " — یک پیوند دوگانه، فرمول عمومی CnH2n");
        b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show([legend], state.step >= 0);
          h.show([formula, bondTxt], state.step >= 0);
          h.show([bromine], state.step >= 3);
          h.show([compare], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
