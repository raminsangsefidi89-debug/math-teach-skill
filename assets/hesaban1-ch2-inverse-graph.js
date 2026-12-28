/* نمودار وارون و تقارن نسبت به y = x */
window.initCustomMathGraph = function (board) {
  "use strict";
  var cfg = {
    hook: "ch2invg",
    slider: { id: "a", out: "aval", min: -2, max: 2, start: 0,
      format: function (v) { return "x = " + window.Hesaban1Stage.toFa(v); } },
    steps: [
      { text: "تابع f(x) = ۲x + ۱ یک خط است؛ سه نقطهٔ آن را علامت می‌زنیم." },
      { text: "در وارون، هر نقطهٔ (a,b) به (b,a) می‌رود؛ پس همه‌چیز آینه می‌شود." },
      { text: "خط y = x نقش آینه را دارد؛ نمودار وارون قرینهٔ نمودار تابع نسبت به همین خط است." },
      { text: "وارون را حساب می‌کنیم: y = ۲x+۱ ⇒ f⁻¹(x) = (x−۱)/۲." },
      { text: "شیب وارون معکوس شیب تابع است: ۲ می‌شود ۱/۲، و دامنه و برد جابه‌جا می‌شوند." },
      { text: "اسلایدر را بکش؛ نقطهٔ نارنجی همیشه قرینهٔ نقطهٔ سبز نسبت به نیم‌ساز است." }
    ],
    scene: function (b, h) {
      h.axes(-3, 5, -3, 5, 1, 1);
      var f = h.curve(function (x) { return 2 * x + 1; }, "#2b5c59", 3);
      var inv = h.curve(function (x) { return (x - 1) / 2; }, "#b7791f", 3);
      f.setAttribute({ visible: true }); inv.setAttribute({ visible: true });
      var mirror = h.dashed([-3, -3], [5, 5], "#8a8175");
      mirror.setAttribute({ visible: true });
      var pF = h.point(0, 1, "#2b5c59");
      var pI = h.point(1, 0, "#b7791f");
      var tie = h.dashed([0, 1], [1, 0], "#c0392b");
      var labF = h.label(-0.9, 1.4, "(0,1)", "#2b5c59", 12, "right");
      var labI = h.label(1.4, -0.5, "(1,0)", "#b7791f", 12, "left");
      return {
        onSlider: function (state) {
          var x = state.value;
          var y = 2 * x + 1;
          pF.moveTo([x, y]); pI.moveTo([y, x]);
          tie.setFirstPoint([x, y]); tie.setSecondPoint([y, x]);
          labF.moveTo([x - 0.2, y + 0.3]);
          labF.setText("(" + window.Hesaban1Stage.toFa(x).replace("-", "−") + "," + window.Hesaban1Stage.toFa(y).replace("-", "−") + ")");
          labI.moveTo([y + 0.25, x - 0.3]);
          labI.setText("(" + window.Hesaban1Stage.toFa(y).replace("-", "−") + "," + window.Hesaban1Stage.toFa(x).replace("-", "−") + ")");
        },
        paint: function (state) {
          h.show([pF, pI, tie, labF, labI], state.step >= 1);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
