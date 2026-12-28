/* دنیایی رنگی با عنصرهای دستهٔ d — شیمی ۲، فصل ۱ (۱-۴) */
window.initCustomMathGraph = function (board) {
  "use strict";

  var IONS = [
    { name: "Cu2+", fa: "مس(II)", color: "#1f6fd0", d: "3d⁹", note: "محلول آبی روشن؛ در سولفات مس دیده می‌شود" },
    { name: "Fe2+", fa: "آهن(II)", color: "#5aa06a", d: "3d⁶", note: "سبز کم‌رنگ؛ در نمک‌های آهن(II)" },
    { name: "Fe3+", fa: "آهن(III)", color: "#c98a12", d: "3d⁵", note: "زرد نارنجی؛ در کلرید آهن(III)" },
    { name: "Ni2+", fa: "نیکل(II)", color: "#2f8f57", d: "3d⁸", note: "سبز؛ در آبکاری نیکل" },
    { name: "Cr3+", fa: "کروم(III)", color: "#6a5acd", d: "3d³", note: "سبز تا بنفش؛ در رنگدانه‌ها" },
    { name: "Zn2+", fa: "روی(II)", color: "#cfc8bb", d: "3d¹⁰", note: "بی‌رنگ، چون زیرلایهٔ d کامل است" }
  ];

  var cfg = {
    hook: "chem11dblock",
    slider: {
      id: "i", out: "ival", min: 0, max: 5, start: 0,
      format: function (v) {
        var ion = IONS[Math.max(0, Math.min(5, Math.round(v)))];
        return ion ? ion.fa : "";
      }
    },
    steps: [
      { text: "دستهٔ d گروه‌های ۳ تا ۱۲ را می‌سازد؛ به آن‌ها فلزهای واسطه می‌گویند." },
      { text: "آرایش الکترونی این فلزها به شکل (n-1)d و ns نوشته می‌شود." },
      { text: "بسیاری از ترکیب‌های این فلزها رنگی‌اند؛ رنگ به الکترون‌های d مربوط است." },
      { text: "اگر زیرلایهٔ d کامل یا خالی باشد، ترکیب بی‌رنگ است: مثل Zn2+ و Sc3+." },
      { text: "کاربردها: فولاد زنگ‌نزن، رنگدانه، کاتالیزگر و باتری." },
      { text: "اسلایدر را بکش و یون‌ها را یکی‌یکی ببین؛ رنگ و آرایش d هر یون نوشته می‌شود." }
    ],
    scene: function (b, h) {
      var swatch = b.create("circle", [[-3.1, 0.7], 1.15], {
        fixed: true, highlight: false, visible: false,
        fillColor: "#1f6fd0", fillOpacity: 0.85,
        strokeColor: "#241f1a", strokeWidth: 1.4
      });
      var swatchTxt = h.label(-3.1, 0.7, "Cu2+", "#ffffff", 18);
      var nameTxt = h.label(0.2, 1.75, "", "#241f1a", 17, "left");
      var dTxt = h.label(0.2, 0.75, "", "#8a4f20", 13, "left");
      var noteTxt = h.label(0.2, -0.1, "", "#241f1a", 12, "left");
      var legend = h.label(0, -2.2, "رنگ ترکیب‌ها ابزار تشخیص آزمایشگاهی است، نه ویژگی همهٔ ترکیب‌های دستهٔ d", "#b7791f", 11);
      var legend2 = h.label(0, -2.85, "نمونهٔ آلیاژ: فولاد زنگ‌نزن = آهن + کروم + نیکل", "#2b5c59", 11);
      var title = h.label(0, 2.9, "یون‌های رنگ‌دار فلزهای واسطه", "#241f1a", 15);

      function apply(state) {
          var ion = IONS[Math.max(0, Math.min(5, Math.round(state.value)))];
          swatch.setAttribute({ fillColor: ion.color });
          swatchTxt.setText(ion.name);
          swatchTxt.setAttribute({ strokeColor: ion.name === "Zn2+" ? "#241f1a" : "#ffffff" });
          nameTxt.setText(ion.fa + "  (" + ion.name + ")");
          dTxt.setText("آرایش الکترونی: " + ion.d);
          noteTxt.setText(ion.note);
          b.update();
      }

      return {
        onSlider: apply,
        paint: function (state) {
          apply(state);
          h.show([title, swatch, swatchTxt, nameTxt, dTxt, noteTxt], state.step >= 1);
          h.show([legend], state.step >= 3);
          h.show([legend2], state.step >= 4);
          b.update();
        }
      };
    }
  };
  window.Hesaban1Stage.start(board, cfg);
};
