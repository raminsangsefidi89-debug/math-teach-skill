/* قدرمطلق به‌معنای فاصله — امتحان نهایی حسابان ۱، خرداد ۱۴۰۳، سؤال ۲-الف
   «فاصلهٔ بین x و ۳ برابر ۷ است» → |x − 3| = 7 → x = ۱۰ یا x = −۴ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "absdist",
    slider: {
      id: "b", out: "bval", min: 1, max: 9, start: 7,
      format: function (value) { return "فاصله = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "قدرمطلق |x − 3| یعنی فاصلهٔ x از عدد ۳ روی محور اعداد." },
      { text: "صورت سؤال می‌گوید این فاصله برابر ۷ است؛ پس دو نقطه با فاصلهٔ ۷ از ۳ داریم." },
      { text: "نقطهٔ سمت راست: ۳ + ۷ = ۱۰." },
      { text: "نقطهٔ سمت چپ: ۳ − ۷ = −۴." },
      { text: "بررسی: |۱۰ − ۳| = ۷ و |−۴ − ۳| = ۷؛ هر دو جواب درست‌اند." },
      { text: "فاصله را با اسلایدر عوض کن؛ همیشه دو جواب متقارن حول ۳ می‌بینی." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      helpers.axes(-8, 13, -3, 3, 2, 3);
      var center = helpers.point(3, 0, "#241f1a");
      center.setAttribute({ visible: true });
      var centerLabel = helpers.label(3, 1.2, "۳", "#241f1a", 14, "middle");
      centerLabel.setAttribute({ visible: true });
      var right = helpers.point(10, 0, "#b7791f");
      var left = helpers.point(-4, 0, "#8a4f20");
      var rightArc = helpers.segment([3, 0], [10, 0], "#b7791f", 5);
      var leftArc = helpers.segment([3, 0], [-4, 0], "#8a4f20", 5);
      var rightLabel = helpers.label(10, 1.3, "۱۰", "#b7791f", 14, "middle");
      var leftLabel = helpers.label(-4, 1.3, "−۴", "#8a4f20", 14, "middle");
      var distanceLabel = helpers.label(6.5, -1.4, "۷", "#b7791f", 13, "middle");
      var distanceLabel2 = helpers.label(-0.5, -1.4, "۷", "#8a4f20", 13, "middle");
      var equation = helpers.label(3, 2.4, "|x − 3| = ۷", "#2b5c59", 16, "middle");
      equation.setAttribute({ visible: true });

      return {
        onSlider: function (state) {
          var d = state.value;
          right.moveTo([3 + d, 0]);
          left.moveTo([3 - d, 0]);
          rightArc.setSecondPoint([3 + d, 0]);
          leftArc.setSecondPoint([3 - d, 0]);
          rightLabel.moveTo([3 + d, 1.3]);
          rightLabel.setText(window.Hesaban1Stage.toFa(3 + d));
          leftLabel.moveTo([3 - d, 1.3]);
          leftLabel.setText(window.Hesaban1Stage.toFa(3 - d).replace("-", "−"));
          distanceLabel.moveTo([3 + d / 2, -1.4]);
          distanceLabel.setText(window.Hesaban1Stage.toFa(d));
          distanceLabel2.moveTo([3 - d / 2, -1.4]);
          distanceLabel2.setText(window.Hesaban1Stage.toFa(d));
          equation.setText("|x − 3| = " + window.Hesaban1Stage.toFa(d));
        },
        paint: function (state) {
          var step = state.step;
          h.show([right, rightArc, rightLabel, distanceLabel], step >= 2);
          h.show([left, leftArc, leftLabel, distanceLabel2], step >= 3);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
