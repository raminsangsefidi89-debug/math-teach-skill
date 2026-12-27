/* حل معادلهٔ گنگ — امتحان نهایی حسابان ۱، خرداد ۱۴۰۳، سؤال ۵
   √(x+1) = x − 5 → x = ۸ ؛ جواب x = ۳ خارجی است */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "radical",
    slider: {
      id: "x", out: "xval", min: 0, max: 12, start: 3,
      format: function (value) { return "x = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "دو طرف معادله را جدا رسم می‌کنیم: منحنی رادیکال و خط y = x − 5." },
      { text: "توان دو بردن سمت راست را باز می‌کند: x + 1 = x² − 10x + 25." },
      { text: "پس x² − 11x + 24 = 0 و دو جواب ظاهری ۸ و ۳ به دست می‌آید." },
      { text: "برای x = ۳ خط در ارتفاع −۲ است ولی رادیکال ۲ می‌شود؛ این جواب خارجی است." },
      { text: "فقط نقطهٔ برخورد واقعی، x = ۸ است: رادیکال ۹ می‌شود ۳ و خط هم ۳." },
      { text: "اسلایدر را بکش و ببین در هر x، فاصلهٔ دو نمودار یعنی اختلاف دو طرف معادله." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      helpers.axes(-2, 12, -8, 10, 2, 2);
      var rootCurve = b.create("functiongraph", [function (x) { return Math.sqrt(x + 1); }, -1, 12],
        { strokeColor: "#2b5c59", strokeWidth: 3, fixed: true, highlight: false, visible: true, name: "" });
      var lineCurve = helpers.curve(function (x) { return x - 5; }, "#b7791f", 3);
      lineCurve.setAttribute({ visible: true });
      var meet = helpers.point(8, 3, "#b7791f");
      var meetLabel = helpers.label(8, 4.4, "(۸ ، ۳)", "#b7791f", 14, "middle");
      var badLine = helpers.point(3, -2, "#c0392b");
      var badCurve = helpers.point(3, 2, "#c0392b");
      var badLabel = helpers.label(4.6, -3.2, "x = ۳ : ۲ ≠ −۲", "#c0392b", 13, "middle");
      var marker = helpers.segment([3, -8], [3, 10], "#8a8175", 1.4, true);
      marker.setAttribute({ visible: true });
      var markerLabel = helpers.label(3, 8.6, "x = ۳", "#8a8175", 13, "middle");
      markerLabel.setAttribute({ visible: true });

      return {
        onSlider: function (state) {
          marker.setFirstPoint([state.value, -8]);
          marker.setSecondPoint([state.value, 10]);
          markerLabel.moveTo([state.value, 8.6]);
          markerLabel.setText("x = " + window.Hesaban1Stage.toFa(state.value));
        },
        paint: function (state) {
          var step = state.step;
          h.show([meet, meetLabel], step >= 4);
          h.show([badLine, badCurve, badLabel], step >= 3);
          h.show([rootCurve], true);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
