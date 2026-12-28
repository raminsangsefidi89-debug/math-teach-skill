/* واکنش‌پذیری فلزها و سری فعالیت — شیمی ۲، فصل ۱ (۱-۶) */
window.initCustomMathGraph = function (board) {
  "use strict";

  var METALS = [
    { sym: "K", fa: "پتاسیم", acid: true, water: "با آب سرد، شدید", cu: true },
    { sym: "Na", fa: "سدیم", acid: true, water: "با آب سرد، شدید", cu: true },
    { sym: "Ca", fa: "کلسیم", acid: true, water: "با آب سرد، ملایم", cu: true },
    { sym: "Mg", fa: "منیزیم", acid: true, water: "با آب گرم", cu: true },
    { sym: "Al", fa: "آلومینیم", acid: true, water: "با بخار آب", cu: true },
    { sym: "Zn", fa: "روی", acid: true, water: "با بخار آب", cu: true },
    { sym: "Fe", fa: "آهن", acid: true, water: "با بخار آب", cu: true },
    { sym: "Cu", fa: "مس", acid: false, water: "واکنش نمی‌دهد", cu: false }
  ];

  var cfg = {
    hook: "chem11react",
    slider: {
      id: "m", out: "mval", min: 0, max: 7, start: 0,
      format: function (v) {
        var m = METALS[Math.max(0, Math.min(7, Math.round(v)))];
        return m ? m.fa : "";
      }
    },
    steps: [
      { text: "فلزها در از دست دادن الکترون یکسان نیستند؛ ترتیب آن‌ها سری فعالیت است." },
      { text: "از بالا به پایین سری، واکنش‌پذیری کم می‌شود: K > Na > Ca > Mg > Al > Zn > Fe > Cu." },
      { text: "فلز بالاتر از هیدروژن، با اسید رقیق گاز هیدروژن آزاد می‌کند." },
      { text: "فلز بالاتر می‌تواند فلز پایین‌تر را از محلول نمکش بیرون براند." },
      { text: "فلزهای پایین سری، مثل مس و طلا، در طبیعت به شکل آزاد یافت می‌شوند." },
      { text: "اسلایدر را بکش؛ برای هر فلز می‌بینی با اسید، با آب و با محلول مس چه می‌کند." }
    ],
    scene: function (b, h) {
      var ys = [3.0, 2.28, 1.56, 0.84, 0.12, -0.6, -1.32, -2.04];
      var names = [], marks = [], i;
      for (i = 0; i < METALS.length; i++) {
        names.push(h.label(-4.6, ys[i], METALS[i].sym + " — " + METALS[i].fa, "#241f1a", 13, "left"));
        marks.push(h.point(-5.4, ys[i], i >= 6 ? "#b7791f" : "#2b5c59"));
      }
      var line = h.segment([-5.6, 3.0], [-5.6, -2.04], "#8a8175", 2);
      var hLine = h.dashed([-5.9, -1.68], [-2.6, -1.68], "#c0392b");
      var hTxt = h.label(-2.45, -1.68, "مرز هیدروژن", "#c0392b", 11, "left");

      var title = h.label(0, 3.0, "سری فعالیت فلزها", "#241f1a", 15);
      var acidTxt = h.label(1.4, 1.9, "", "#241f1a", 12, "left");
      var waterTxt = h.label(1.4, 1.2, "", "#241f1a", 12, "left");
      var cuTxt = h.label(1.4, 0.5, "", "#241f1a", 12, "left");
      var verdict = h.label(1.4, -0.4, "", "#8a4f20", 12, "left");
      var note = h.label(-0.4, -2.85, "قاعده: فلز بالاتر، فلز پایین‌تر را از نمکش بیرون می‌راند", "#2b5c59", 11);

      function apply(state) {
          var k = Math.max(0, Math.min(7, Math.round(state.value)));
          var m = METALS[k];
          for (var j = 0; j < marks.length; j++) {
            marks[j].setAttribute({ size: j === k ? 7 : 4, fillColor: j === k ? "#c0392b" : (j >= 6 ? "#b7791f" : "#2b5c59") });
          }
          acidTxt.setText("با اسید رقیق: " + (m.acid ? "واکنش می‌دهد و گاز هیدروژن آزاد می‌شود" : "واکنش نمی‌دهد"));
          waterTxt.setText("با آب: " + m.water);
          cuTxt.setText("با محلول مس(II): " + (m.cu ? "مس را رسوب می‌دهد" : "واکنش نمی‌دهد"));
          verdict.setText("جایگاه " + window.Hesaban1Stage.toFa(k + 1) + " از " + window.Hesaban1Stage.toFa(8) + " در سری فعالیت");
          b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show(names.concat(marks), state.step >= 0);
          h.show([line, title], state.step >= 1);
          h.show([hLine, hTxt], state.step >= 2);
          h.show([acidTxt], state.step >= 2);
          h.show([waterTxt], state.step >= 2);
          h.show([cuTxt, verdict], state.step >= 3);
          h.show([note], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
