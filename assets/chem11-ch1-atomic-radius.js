/* شعاع اتم و رفتار عنصرها — شیمی ۲، فصل ۱ (۱-۳) */
window.initCustomMathGraph = function (board) {
  "use strict";

  var DATA = {
    2: [["Li", 152], ["Be", 112], ["B", 85], ["C", 77], ["N", 75], ["O", 73], ["F", 71]],
    3: [["Na", 186], ["Mg", 160], ["Al", 143], ["Si", 117], ["P", 110], ["S", 103], ["Cl", 99]],
    4: [["K", 227], ["Ca", 197], ["Ga", 135], ["Ge", 122], ["As", 120], ["Se", 119], ["Br", 114]]
  };
  var SCALE = 25;

  var cfg = {
    hook: "chem11radius",
    slider: {
      id: "p", out: "pval", min: 2, max: 4, start: 3,
      format: function (v) { return "تناوب " + window.Hesaban1Stage.toFa(v); }
    },
    steps: [
      { text: "شعاع اتم، نصف فاصلهٔ بین هستهٔ دو اتم یکسان است؛ یکای آن پیکومتر است." },
      { text: "در یک تناوب از چپ به راست، بار هسته زیاد می‌شود ولی لایه عوض نمی‌شود؛ پس اتم کوچک‌تر می‌شود." },
      { text: "در یک گروه از بالا به پایین، یک لایهٔ جدید اضافه می‌شود؛ پس اتم بزرگ‌تر می‌شود." },
      { text: "کاتیون از اتم مادر کوچک‌تر و آنیون از آن بزرگ‌تر است." },
      { text: "در یون‌های هم‌آرایش، هرچه بار هسته بیشتر باشد شعاع کمتر است." },
      { text: "اسلایدر را بکش و تناوب ۲، ۳ و ۴ را مقایسه کن؛ ستون‌ها همان روند را نشان می‌دهند." }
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

      var xs = [1.0, 3.6, 6.2, 8.8, 11.4, 14.0, 16.6];
      var bars = [], syms = [], vals = [], i;
      for (i = 0; i < 7; i++) {
        bars.push(h.segment([xs[i], 0], [xs[i], 5], "#2b5c59", 16));
        syms.push(h.label(xs[i], -0.55, "", "#241f1a", 13));
        vals.push(h.label(xs[i], 5.5, "", "#8a4f20", 10));
      }
      var base = h.segment([0, 0], [19, 0], "#8a8175", 1.6);
      var axisTxt = h.label(9.5, -1.25, "عنصرهای یک تناوب، از چپ به راست", "#8a8175", 11);
      var title = h.label(9.5, 10.4, "", "#241f1a", 15);
      var note = h.label(9.5, 9.4, "شعاع اتمی بر حسب پیکومتر", "#8a4f20", 11);
      var verdict = h.label(9.5, -2.0, "شعاع در تناوب کم می‌شود، ولی از تناوبی به تناوب بعد بزرگ‌تر می‌شود", "#b7791f", 11);
      base.setAttribute({ visible: true });

      function apply(p) {
        var row = DATA[p] || DATA[3];
        for (var k = 0; k < 7; k++) {
          var r = row[k] ? row[k][1] : 0;
          moveSeg(bars[k], [xs[k], 0], [xs[k], Math.max(0.4, r / SCALE)]);
          bars[k].setAttribute({ strokeColor: p === 2 ? "#2b5c59" : (p === 3 ? "#8a4f20" : "#6a5acd") });
          syms[k].setText(row[k] ? row[k][0] : "");
          vals[k].moveTo([xs[k], Math.max(0.4, r / SCALE) + 0.45]);
          vals[k].setText(window.Hesaban1Stage.toFa(r));
        }
        title.setText("تناوب " + window.Hesaban1Stage.toFa(p) + ": شعاع از چپ به راست کم می‌شود");
      }

      return {
        onSlider: function (state) { apply(Math.round(state.value)); b.update(); },
        paint: function (state) {
          apply(Math.round(state.value || 3));
          h.show(bars.concat(syms, vals), state.step >= 0);
          h.show([title, note], state.step >= 1);
          h.show([axisTxt], state.step >= 2);
          h.show([verdict], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
