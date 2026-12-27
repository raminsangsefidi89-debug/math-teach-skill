/* نامعادلهٔ قدرمطلق — تمرین هم‌خانوادهٔ سؤال ۲-الف امتحان نهایی حسابان ۱، خرداد ۱۴۰۳
   |x − 3| < 7 → −۴ < x < ۱۰ */
window.initCustomMathGraph = function (board) {
  "use strict";
  var h = null;
  var cfg = {
    hook: "absineq",
    slider: {
      id: "x", out: "xval", min: -8, max: 12, start: 0,
      format: function (value) { return "x = " + window.Hesaban1Stage.toFa(value); }
    },
    steps: [
      { text: "این‌بار نامعادله داریم: |x − 3| < 7؛ یعنی فاصلهٔ x از ۳ کمتر از ۷ باشد." },
      { text: "قاعده: قدرمطلق کوچک‌تر از ۷ یعنی −۷ < x − 3 < 7؛ جواب یک بازه است." },
      { text: "کران بالا: x − 3 < 7 پس x < ۱۰." },
      { text: "کران پایین: x − 3 > −۷ پس x > −۴ (با منفی‌شدن، جهت نامعادله برمی‌گردد)." },
      { text: "جواب: بازهٔ باز (−۴، ۱۰)؛ دو سر بازه خودشان جواب نیستند." },
      { text: "اسلایدر را بکش: هر x داخل بازه، فاصلهٔ کمتر از ۷ دارد و جواب است." }
    ],
    scene: function (b, helpers) {
      h = helpers;
      helpers.axes(-9, 13, -3, 3, 2, 3);
      var band = helpers.segment([-4, 0], [10, 0], "#b7791f", 7);
      var openLeft = helpers.point(-4, 0, "#fcf9f3");
      var openRight = helpers.point(10, 0, "#fcf9f3");
      openLeft.setAttribute({ strokeColor: "#8a4f20", strokeWidth: 2, fillColor: "#fcf9f3", size: 4 });
      openRight.setAttribute({ strokeColor: "#8a4f20", strokeWidth: 2, fillColor: "#fcf9f3", size: 4 });
      var leftText = helpers.label(-4, 1.3, "−۴ (باز)", "#8a4f20", 13, "middle");
      var rightText = helpers.label(10, 1.3, "۱۰ (باز)", "#8a4f20", 13, "middle");
      var marker = helpers.point(0, 0, "#2b5c59");
      var markerLabel = helpers.label(0, -1.4, "x = ۰ : |x−3| = ۳", "#2b5c59", 13, "middle");
      var answer = helpers.label(-8.6, 2.4, "−۴ < x < ۱۰", "#b7791f", 16, "left");

      return {
        onSlider: function (state) {
          var x = state.value;
          marker.moveTo([x, 0]);
          markerLabel.moveTo([x, -1.4]);
          markerLabel.setText("x = " + window.Hesaban1Stage.toFa(x).replace("-", "−") +
            " : |x−3| = " + window.Hesaban1Stage.toFa(Math.abs(x - 3)));
        },
        paint: function (state) {
          var step = state.step;
          h.show([band], step >= 1);
          h.show([rightText], step >= 2);
          h.show([leftText], step >= 3);
          h.show([openLeft, openRight, answer], step >= 4);
          h.show([marker, markerLabel], step >= 5);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
