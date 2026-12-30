/* ==========================================================================
   دروس جامع — موتور تعاملی صفحه‌های جامع
   بدون هیچ کتابخانهٔ بیرونی؛ نمودارها SVG و شبیه‌سازی‌ها Canvas هستند.
   API: window.JameUI.init(document) / window.JameUI.destroy()
   ========================================================================== */
(function () {
  "use strict";

  var MINUS = "\u2212";
  var numberFormat = null;
  try {
    numberFormat = new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 2 });
  } catch (_) {
    numberFormat = null;
  }

  function fa(value) {
    var n = Number(value);
    if (!isFinite(n)) return "—";
    if (Object.is(n, -0)) n = 0;
    var negative = n < 0;
    var text;
    if (numberFormat) {
      text = numberFormat.format(Math.abs(n));
    } else {
      text = String(Math.round(Math.abs(n) * 100) / 100).replace(".", "٫");
    }
    return (negative ? MINUS : "") + text;
  }

  function kj(value) {
    return fa(value) + " kJ";
  }

  function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
  }

  function pick(root, selector) {
    return root ? root.querySelector(selector) : null;
  }

  function each(root, selector, fn) {
    if (!root) return;
    var nodes = root.querySelectorAll(selector);
    for (var i = 0; i < nodes.length; i++) fn(nodes[i], i);
  }

  function setText(node, text) {
    if (node && node.textContent !== text) node.textContent = text;
  }

  function svgWrap(width, height, inner, extraClass) {
    return (
      '<svg viewBox="0 0 ' +
      width +
      " " +
      height +
      '" role="img" class="' +
      (extraClass || "jame-diagram") +
      '" xmlns="http://www.w3.org/2000/svg" font-family="Vazirmatn, Tahoma, sans-serif">' +
      inner +
      "</svg>"
    );
  }

  /* ------------------------------------------------------------------ */
  /* ۱) آزمایشگاه گرماسنج                                              */
  /* ------------------------------------------------------------------ */

  function setupCalorimetry(lab) {
    var mass = pick(lab, '[data-in="mass"]');
    var material = pick(lab, '[data-in="material"]');
    if (!mass || !material) return;

    var dt = pick(lab, '[data-in="dt"]');
    var out = {
      mass: pick(lab, '[data-out="mass"]'),
      dt: pick(lab, '[data-out="dt"]'),
      q: pick(lab, '[data-out="q"]'),
      qkj: pick(lab, '[data-out="qkj"]'),
      cap: pick(lab, '[data-out="cap"]'),
      thermo: pick(lab, '[data-out="thermo"]'),
      compare: pick(lab, '[data-out="compare"]'),
      note: pick(lab, '[data-out="note"]')
    };
    var compareMode = "water";

    function render() {
      var m = Number(mass.value) || 0;
      var c = Number(material.value) || 4.18;
      var d = dt ? Number(dt.value) || 0 : 0;
      var name = material.options[material.selectedIndex]
        ? material.options[material.selectedIndex].getAttribute("data-name") || "مادّه"
        : "مادّه";

      var q = m * c * d;
      var cap = m * c;

      setText(out.mass, fa(m) + " گرم");
      setText(out.dt, fa(d) + " °C");
      setText(out.q, fa(q) + " J");
      setText(out.qkj, fa(q / 1000) + " kJ");
      setText(out.cap, fa(cap));
      if (out.thermo) out.thermo.style.height = clamp(12 + (d / 90) * 84, 12, 100) + "%";

      var other = compareMode === "water" ? 4.18 : 0.45;
      var otherName = compareMode === "water" ? "آب" : "آهن";
      var max = Math.max(q, m * other * d) || 1;
      var rows = [
        { label: name, value: q, cls: "" },
        { label: otherName + " (هم‌جرم، هم‌ΔT)", value: m * other * d, cls: " jame-bar__fill--alt" }
      ];
      if (out.compare) {
        out.compare.innerHTML = rows
          .map(function (row) {
            var pct = clamp((row.value / max) * 100, 2, 100);
            return (
              '<div class="jame-bar"><span>' +
              row.label +
              '</span><span class="jame-bar__track"><span class="jame-bar__fill' +
              row.cls +
              '" data-w="' +
              pct +
              '"></span></span><span class="jame-bar__value">' +
              fa(row.value / 1000) +
              " kJ</span></div>"
            );
          })
          .join("");
        each(out.compare, ".jame-bar__fill", function (bar) {
          bar.style.width = (bar.getAttribute("data-w") || 0) + "%";
        });
      }

      if (out.note) {
        out.note.textContent =
          "q = " +
          fa(m) +
          " × " +
          fa(c) +
          " × " +
          fa(d) +
          " = " +
          fa(q) +
          " ژول. با " +
          otherName +
          " برای همین ΔT فقط " +
          fa((m * other * d) / 1000) +
          " کیلوژول لازم بود؛ چون گرمای ویژهٔ " +
          otherName +
          " " +
          fa(other) +
          " است.";
      }
    }

    mass.addEventListener("input", render);
    if (dt) dt.addEventListener("input", render);
    material.addEventListener("change", render);
    each(lab, "[data-cal-compare]", function (btn) {
      btn.addEventListener("click", function () {
        compareMode = btn.getAttribute("data-cal-compare");
        each(lab, "[data-cal-compare]", function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        render();
      });
    });
    render();
  }

  /* ------------------------------------------------------------------ */
  /* ۲) نمودار سطح انرژی                                               */
  /* ------------------------------------------------------------------ */

  function setupEnergy(lab) {
    var dhSlider = pick(lab, '[data-in="dh"]');
    var molesSlider = pick(lab, '[data-in="moles"]');
    if (!dhSlider) return;

    var out = {
      dhLabel: pick(lab, '[data-out="dhLabel"]'),
      moles: pick(lab, '[data-out="moles"]'),
      dhValue: pick(lab, '[data-out="dhValue"]'),
      qTotal: pick(lab, '[data-out="qTotal"]'),
      verdict: pick(lab, '[data-out="verdict"]'),
      diagram: pick(lab, '[data-out="diagram"]'),
      note: pick(lab, '[data-out="energyNote"]')
    };
    var kind = "exo";

    function render() {
      var dh = Number(dhSlider.value) || 250;
      var moles = molesSlider ? Number(molesSlider.value) || 1 : 1;
      var signed = kind === "exo" ? -dh : dh;

      setText(out.dhLabel, fa(signed) + " kJ/mol");
      setText(out.moles, fa(moles) + " mol");
      setText(out.dhValue, fa(signed) + " kJ/mol");
      setText(out.qTotal, fa(Math.abs(signed) * moles) + " kJ");
      setText(out.verdict, kind === "exo" ? "گرماده" : "گرماگیر");

      var topY, bottomY, reactantY, productY;
      if (kind === "exo") {
        reactantY = 95;
        productY = 95 + (dh / 500) * 130;
      } else {
        reactantY = 225;
        productY = 225 - (dh / 500) * 130;
      }
      topY = Math.min(reactantY, productY);
      bottomY = Math.max(reactantY, productY);

      var arrowColor = kind === "exo" ? "#ff2d78" : "#46e5d5";
      var arrowX = 430;
      var fromY = kind === "exo" ? reactantY + 8 : productY + 8;
      var toY = kind === "exo" ? productY - 8 : reactantY - 8;
      var midY = (fromY + toY) / 2;

      var inner =
        '<rect width="640" height="300" fill="#0b0212"></rect>' +
        '<line x1="60" y1="265" x2="600" y2="265" stroke="#4b3564" stroke-width="2"></line>' +
        '<line x1="60" y1="265" x2="60" y2="35" stroke="#4b3564" stroke-width="2"></line>' +
        '<text x="66" y="30" fill="#a893c6" font-size="12">انرژی (kJ/mol)</text>' +
        '<text x="596" y="288" fill="#a893c6" font-size="12" text-anchor="end">پیشرفت واکنش</text>' +
        /* سطح واکنش‌دهنده‌ها */
        '<line x1="90" y1="' +
        reactantY +
        '" x2="330" y2="' +
        reactantY +
        '" stroke="#a855f7" stroke-width="4" stroke-linecap="round"></line>' +
        '<text x="210" y="' +
        (reactantY - 12) +
        '" fill="#edd9ff" font-size="13" text-anchor="middle">واکنش‌دهنده‌ها</text>' +
        /* سطح فرآورده‌ها */
        '<line x1="360" y1="' +
        productY +
        '" x2="600" y2="' +
        productY +
        '" stroke="#ff2d78" stroke-width="4" stroke-linecap="round"></line>' +
        '<text x="480" y="' +
        (productY - 12) +
        '" fill="#ffd9e6" font-size="13" text-anchor="middle">فرآورده‌ها</text>' +
        /* منحنی مسیر */
        '<path d="M120 ' +
        reactantY +
        " Q 240 " +
        (topY - 30) +
        " 360 " +
        productY +
        '" fill="none" stroke="#6d28d9" stroke-width="3" stroke-dasharray="8 7"></path>' +
        /* فلش ΔH */
        '<line x1="' +
        arrowX +
        '" y1="' +
        fromY +
        '" x2="' +
        arrowX +
        '" y2="' +
        toY +
        '" stroke="' +
        arrowColor +
        '" stroke-width="3" stroke-linecap="round"></line>' +
        '<circle cx="' +
        arrowX +
        '" cy="' +
        fromY +
        '" r="5" fill="' +
        arrowColor +
        '"></circle>' +
        '<circle cx="' +
        arrowX +
        '" cy="' +
        toY +
        '" r="5" fill="' +
        arrowColor +
        '"></circle>' +
        '<text x="' +
        (arrowX - 12) +
        '" y="' +
        (midY + 5) +
        '" fill="#fff" font-size="14" font-weight="700" text-anchor="end">ΔH = ' +
        fa(signed) +
        "</text>" +
        '<text x="320" y="' +
        (bottomY + 34) +
        '" fill="#a893c6" font-size="11" text-anchor="middle">اختلاف ارتفاع دو سطح = ΔH</text>';

      if (out.diagram) out.diagram.innerHTML = svgWrap(640, 300, inner);

      if (out.note) {
        out.note.textContent =
          kind === "exo"
            ? "انرژی فرآورده‌ها " + fa(dh) + " کیلوژول بر مول کمتر است؛ این انرژی به محیط می‌رود و محیط گرم می‌شود."
            : "فرآورده‌ها " + fa(dh) + " کیلوژول بر مول پرانرژی‌ترند؛ این انرژی از محیط گرفته می‌شود و محیط سرد می‌شود.";
      }
    }

    dhSlider.addEventListener("input", render);
    if (molesSlider) molesSlider.addEventListener("input", render);
    each(lab, "[data-energy-kind]", function (btn) {
      btn.addEventListener("click", function () {
        kind = btn.getAttribute("data-energy-kind");
        each(lab, "[data-energy-kind]", function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        render();
      });
    });
    render();
  }

  /* ------------------------------------------------------------------ */
  /* ۳) آنتالپی پیوند                                                 */
  /* ------------------------------------------------------------------ */

  var BOND_REACTIONS = {
    hcl: {
      eq: "H₂ + Cl₂ → ۲ HCl",
      broken: [{ label: "H–H", n: 1, e: 436 }, { label: "Cl–Cl", n: 1, e: 243 }],
      formed: [{ label: "H–Cl", n: 2, e: 431 }]
    },
    ammonia: {
      eq: "N₂ + ۳H₂ → ۲ NH₃",
      broken: [{ label: "N≡N", n: 1, e: 941 }, { label: "H–H", n: 3, e: 436 }],
      formed: [{ label: "N–H", n: 6, e: 391 }]
    },
    water: {
      eq: "۲H₂ + O₂ → ۲ H₂O",
      broken: [{ label: "H–H", n: 2, e: 436 }, { label: "O=O", n: 1, e: 498 }],
      formed: [{ label: "O–H", n: 4, e: 463 }]
    },
    methane: {
      eq: "CH₄ + ۲O₂ → CO₂ + ۲H₂O",
      broken: [{ label: "C–H", n: 4, e: 413 }, { label: "O=O", n: 2, e: 498 }],
      formed: [{ label: "C=O", n: 2, e: 799 }, { label: "O–H", n: 4, e: 463 }]
    }
  };

  function sumBonds(list) {
    var total = 0;
    for (var i = 0; i < list.length; i++) total += list[i].n * list[i].e;
    return total;
  }

  function setupBonds(lab) {
    var select = pick(lab, '[data-in="reaction"]');
    if (!select) return;
    var out = {
      broken: pick(lab, '[data-out="broken"]'),
      formed: pick(lab, '[data-out="formed"]'),
      dh: pick(lab, '[data-out="dh"]'),
      diagram: pick(lab, '[data-out="bondDiagram"]'),
      bars: pick(lab, '[data-out="bondBars"]'),
      note: pick(lab, '[data-out="bondNote"]')
    };

    function render() {
      var data = BOND_REACTIONS[select.value] || BOND_REACTIONS.hcl;
      var broken = sumBonds(data.broken);
      var formed = sumBonds(data.formed);
      var dh = broken - formed;

      setText(out.broken, fa(broken) + " kJ");
      setText(out.formed, fa(formed) + " kJ");
      setText(out.dh, fa(dh) + " kJ");

      var max = Math.max(broken, formed) || 1;
      var rows = [
        { label: "شکستن پیوند", value: broken, cls: "" },
        { label: "ساختن پیوند", value: formed, cls: " jame-bar__fill--alt" }
      ];
      if (out.bars) {
        out.bars.innerHTML = rows
          .map(function (row) {
            return (
              '<div class="jame-bar"><span>' +
              row.label +
              '</span><span class="jame-bar__track"><span class="jame-bar__fill' +
              row.cls +
              '" data-w="' +
              clamp((row.value / max) * 100, 3, 100) +
              '"></span></span><span class="jame-bar__value">' +
              fa(row.value) +
              "</span></div>"
            );
          })
          .join("");
        each(out.bars, ".jame-bar__fill", function (bar) {
          bar.style.width = (bar.getAttribute("data-w") || 0) + "%";
        });
      }

      var inner =
        '<rect width="640" height="230" fill="#0b0212"></rect>' +
        '<text x="320" y="30" fill="#fff" font-size="16" font-weight="700" text-anchor="middle">' +
        data.eq +
        "</text>" +
        '<rect x="40" y="60" width="230" height="140" rx="14" fill="rgba(168,85,247,0.16)" stroke="#a855f7"></rect>' +
        '<text x="155" y="86" fill="#edd9ff" font-size="13" text-anchor="middle">شکستن (انرژی می‌گیرد)</text>' +
        '<text x="155" y="128" fill="#fff" font-size="22" font-weight="700" text-anchor="middle">+' +
        fa(broken) +
        "</text>" +
        '<rect x="370" y="60" width="230" height="140" rx="14" fill="rgba(255,45,120,0.16)" stroke="#ff2d78"></rect>' +
        '<text x="485" y="86" fill="#ffd9e6" font-size="13" text-anchor="middle">ساختن (انرژی می‌دهد)</text>' +
        '<text x="485" y="128" fill="#fff" font-size="22" font-weight="700" text-anchor="middle">' +
        MINUS +
        fa(formed) +
        "</text>" +
        '<path d="M275 130 H 355" stroke="#d7ff4a" stroke-width="3" stroke-linecap="round"></path>' +
        '<path d="M342 118 L 360 130 L 342 142" fill="none" stroke="#d7ff4a" stroke-width="3" stroke-linecap="round"></path>' +
        '<text x="320" y="196" fill="#fff" font-size="15" font-weight="700" text-anchor="middle">ΔH = ' +
        fa(dh) +
        " kJ/mol</text>";

      if (out.diagram) out.diagram.innerHTML = svgWrap(640, 230, inner);

      if (out.note) {
        out.note.textContent =
          dh < 0
            ? "پیوندهای ساخته‌شده " + fa(Math.abs(dh)) + " کیلوژول قوی‌ترند؛ واکنش گرماده است."
            : "شکستن پیوندها " + fa(dh) + " کیلوژول بیشتر انرژی می‌خواهد؛ واکنش گرماگیر است.";
      }
    }

    select.addEventListener("change", render);
    render();
  }

  /* ------------------------------------------------------------------ */
  /* ۴) سوخت‌ها                                                         */
  /* ------------------------------------------------------------------ */

  var FUELS = [
    { key: "hydrogen", name: "هیدروژن", formula: "H₂", dh: 286, M: 2 },
    { key: "methane", name: "متان", formula: "CH₄", dh: 890, M: 16 },
    { key: "methanol", name: "متانول", formula: "CH₃OH", dh: 726, M: 32 },
    { key: "ethanol", name: "اتانول", formula: "C₂H₅OH", dh: 1367, M: 46 },
    { key: "propane", name: "پروپان", formula: "C₃H₈", dh: 2220, M: 44 },
    { key: "octane", name: "اکتان", formula: "C₈H₁₈", dh: 5471, M: 114 },
    { key: "glucose", name: "گلوکز", formula: "C₆H₁₂O₆", dh: 2808, M: 180 }
  ];

  function setupFuel(lab) {
    var select = pick(lab, '[data-in="fuel"]');
    var massInput = pick(lab, '[data-in="fuelMass"]');
    if (!select) return;
    var unit = "mol";
    var out = {
      mass: pick(lab, '[data-out="fuelMass"]'),
      dh: pick(lab, '[data-out="fuelDh"]'),
      perGram: pick(lab, '[data-out="fuelPerGram"]'),
      total: pick(lab, '[data-out="fuelTotal"]'),
      bars: pick(lab, '[data-out="fuelBars"]'),
      note: pick(lab, '[data-out="fuelNote"]')
    };

    function render() {
      var mass = massInput ? Number(massInput.value) || 0 : 10;
      var selected = null;
      for (var i = 0; i < FUELS.length; i++) if (FUELS[i].key === select.value) selected = FUELS[i];
      if (!selected) selected = FUELS[0];

      var perGram = selected.dh / selected.M;
      var total = unit === "gram" ? perGram * mass : selected.dh * (mass / selected.M);

      setText(out.mass, fa(mass) + " گرم");
      setText(out.dh, MINUS + fa(selected.dh) + " kJ/mol");
      setText(out.perGram, fa(perGram) + " kJ/g");
      setText(out.total, fa(total) + " kJ");

      var values = FUELS.map(function (fuel) {
        return {
          key: fuel.key,
          name: fuel.name,
          value: unit === "gram" ? fuel.dh / fuel.M : fuel.dh
        };
      });
      var max = 0;
      for (var k = 0; k < values.length; k++) max = Math.max(max, values[k].value);

      if (out.bars) {
        out.bars.innerHTML = values
          .map(function (row) {
            var active = row.key === select.value;
            return (
              '<div class="jame-bar"><span style="color:' +
              (active ? "#fff" : "#c9b8e4") +
              '">' +
              row.name +
              '</span><span class="jame-bar__track"><span class="jame-bar__fill' +
              (active ? "" : " jame-bar__fill--alt") +
              '" data-w="' +
              clamp((row.value / max) * 100, 3, 100) +
              '"></span></span><span class="jame-bar__value">' +
              fa(row.value) +
              "</span></div>"
            );
          })
          .join("");
        each(out.bars, ".jame-bar__fill", function (bar) {
          bar.style.width = (bar.getAttribute("data-w") || 0) + "%";
        });
      }

      if (out.note) {
        out.note.textContent =
          selected.name +
          " (" +
          selected.formula +
          ") با جرم مولی " +
          fa(selected.M) +
          " گرم بر مول، به ازای هر گرم " +
          fa(perGram) +
          " کیلوژول می‌دهد؛ " +
          fa(mass) +
          " گرم از آن " +
          fa(total) +
          " کیلوژول انرژی آزاد می‌کند. علامت منفی یعنی گرما به محیط می‌رود.";
      }
    }

    select.addEventListener("change", render);
    if (massInput) massInput.addEventListener("input", render);
    each(lab, "[data-fuel-unit]", function (btn) {
      btn.addEventListener("click", function () {
        unit = btn.getAttribute("data-fuel-unit");
        each(lab, "[data-fuel-unit]", function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        render();
      });
    });
    render();
  }

  /* ------------------------------------------------------------------ */
  /* ۵) قانون هس                                                       */
  /* ------------------------------------------------------------------ */

  function setupHess(lab) {
    var out = {
      result: pick(lab, '[data-out="hessResult"]'),
      note: pick(lab, '[data-out="hessNote"]'),
      diagram: pick(lab, '[data-out="hessDiagram"]')
    };
    var r1 = -393.5;
    var r2 = -283.0;
    var result = r1 - r2;
    var mode = "direct";

    function render() {
      setText(out.result, fa(result) + " kJ/mol");

      var stepHighlight =
        mode === "steps"
          ? 'stroke="#d7ff4a" stroke-width="4"'
          : 'stroke="#6d28d9" stroke-width="2.5" stroke-dasharray="7 6"';

      var inner =
        '<rect width="680" height="330" fill="#0b0212"></rect>' +
        /* گره‌ها */
        '<rect x="250" y="30" width="180" height="54" rx="12" fill="rgba(168,85,247,0.2)" stroke="#a855f7"></rect>' +
        '<text x="340" y="63" fill="#fff" font-size="15" text-anchor="middle">C(s) + O₂(g)</text>' +
        '<rect x="480" y="30" width="170" height="54" rx="12" fill="rgba(255,45,120,0.2)" stroke="#ff2d78"></rect>' +
        '<text x="565" y="63" fill="#fff" font-size="15" text-anchor="middle">CO₂(g)</text>' +
        '<rect x="250" y="215" width="180" height="54" rx="12" fill="rgba(70,229,213,0.16)" stroke="#46e5d5"></rect>' +
        '<text x="340" y="248" fill="#fff" font-size="15" text-anchor="middle">CO(g) + ½O₂</text>' +

        /* مسیر مستقیم */
        '<path d="M430 57 H 480" stroke="#ff2d78" stroke-width="3" stroke-linecap="round"></path>' +
        '<text x="455" y="48" fill="#ffd9e6" font-size="12" text-anchor="middle">' +
        fa(r1) +
        "</text>" +

        /* مسیر دو مرحله‌ای */
        '<path d="M340 84 V 215" ' +
        stepHighlight +
        ' fill="none" stroke-linecap="round"></path>' +
        '<text x="352" y="150" fill="#d7ff4a" font-size="12">' +
        (mode === "steps" ? "ΔH = " + fa(result) + " (مجهول)" : "مسیر دو مرحله‌ای") +
        "</text>" +
        '<path d="M430 242 H 480 V 100" ' +
        stepHighlight +
        ' fill="none" stroke-linecap="round"></path>' +
        '<text x="530" y="180" fill="#d7ff4a" font-size="12" text-anchor="middle">' +
        fa(-r2) +
        " (برعکس)</text>" +

        '<text x="340" y="302" fill="#a893c6" font-size="12" text-anchor="middle">' +
        (mode === "steps"
          ? "ΔH = (−۳۹۳٫۵) − (−۲۸۳٫۰) = −۱۱۰٫۵"
          : "مسیر مستقیم به CO اندازه‌گیری نشده است") +
        "</text>";

      if (out.diagram) out.diagram.innerHTML = svgWrap(680, 330, inner);

      if (out.note) {
        out.note.textContent =
          mode === "direct"
            ? "واکنش C + ½O₂ → CO در گرماسنج سخت اندازه‌گیری می‌شود، چون مقداری CO₂ هم تولید می‌شود."
            : "مرحلهٔ دوم را برعکس کردیم، پس علامتش مثبت شد: ‎(−۳۹۳٫۵) + (+۲۸۳٫۰) = −۱۱۰٫۵ کیلوژول بر مول.";
      }
    }

    each(lab, "[data-hess]", function (btn) {
      btn.addEventListener("click", function () {
        mode = btn.getAttribute("data-hess");
        each(lab, "[data-hess]", function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        render();
      });
    });
    render();
  }

  /* ------------------------------------------------------------------ */
  /* ۶) سرعت واکنش (شبیه‌سازی ذره‌ها)                                    */
  /* ------------------------------------------------------------------ */

  function setupKinetics(lab) {
    var canvas = pick(lab, '[data-out="arena"]');
    var temp = pick(lab, '[data-in="temp"]');
    var conc = pick(lab, '[data-in="conc"]');
    var surface = pick(lab, '[data-in="surface"]');
    if (!canvas || !temp || !conc) return;

    var out = {
      temp: pick(lab, '[data-out="temp"]'),
      conc: pick(lab, '[data-out="conc"]'),
      surface: pick(lab, '[data-out="surface"]'),
      rate: pick(lab, '[data-out="rate"]'),
      collisions: pick(lab, '[data-out="collisions"]'),
      rateBar: pick(lab, '[data-out="rateBar"]'),
      note: pick(lab, '[data-out="kinNote"]')
    };

    var ctx = canvas.getContext("2d");
    var particles = [];
    var catalyst = false;
    var effectiveRecent = [];
    var frame = null;
    var running = false;
    var lastTime = 0;
    var reduced = document.documentElement.getAttribute("data-reduce-motion") === "true";
    var SURFACE_LABELS = ["قطعهٔ درشت", "خرده‌شده", "پودر"];

    function makeParticle(width, height) {
      return {
        x: Math.random() * width,
        y: Math.random() * height,
        angle: Math.random() * Math.PI * 2,
        type: "A",
        glow: 0
      };
    }

    function countA() {
      var n = 0;
      for (var i = 0; i < particles.length; i++) if (particles[i].type === "A") n++;
      return n;
    }

    function syncCount(width, height) {
      var target = Math.round(Number(conc.value) || 40);
      while (particles.length < target) particles.push(makeParticle(width, height));
      while (particles.length > target) particles.pop();
    }

    function resize() {
      var rect = canvas.getBoundingClientRect();
      var ratio = Math.min(window.devicePixelRatio || 1, 2);
      var width = Math.max(240, Math.round(rect.width || canvas.width));
      var height = Math.round(width * 0.58);
      canvas.width = Math.round(width * ratio);
      canvas.height = Math.round(height * ratio);
      canvas.style.height = height + "px";
      ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
      syncCount(width, height);
      for (var i = 0; i < particles.length; i++) {
        particles[i].x = clamp(particles[i].x, 8, width - 8);
        particles[i].y = clamp(particles[i].y, 8, height - 8);
      }
      draw(width, height);
    }

    function speedFactor() {
      var t = Number(temp.value) || 25;
      return 0.35 + (t / 100) * 1.9;
    }

    function draw(width, height) {
      ctx.clearRect(0, 0, width, height);
      var glow = ctx.createRadialGradient(width / 2, height / 2, 10, width / 2, height / 2, width * 0.7);
      glow.addColorStop(0, "rgba(109,40,217,0.28)");
      glow.addColorStop(1, "rgba(8,1,15,0)");
      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, width, height);

      for (var i = 0; i < particles.length; i++) {
        var p = particles[i];
        var isA = p.type === "A";
        ctx.beginPath();
        ctx.arc(p.x, p.y, 5.4, 0, Math.PI * 2);
        ctx.fillStyle = isA ? "#6ea8ff" : "#ff5ba1";
        ctx.shadowColor = isA ? "rgba(110,168,255,0.85)" : "rgba(255,91,161,0.85)";
        ctx.shadowBlur = p.glow > 0 ? 16 : 8;
        ctx.fill();
        ctx.shadowBlur = 0;
      }
    }

    function step(dt, width, height) {
      var speed = 46 * speedFactor();
      var i;
      for (i = 0; i < particles.length; i++) {
        var p = particles[i];
        p.angle += (Math.random() - 0.5) * 0.9;
        p.x += Math.cos(p.angle) * speed * dt;
        p.y += Math.sin(p.angle) * speed * dt;
        if (p.x < 6 || p.x > width - 6) {
          p.angle = Math.PI - p.angle;
          p.x = clamp(p.x, 6, width - 6);
        }
        if (p.y < 6 || p.y > height - 6) {
          p.angle = -p.angle;
          p.y = clamp(p.y, 6, height - 6);
        }
        if (p.glow > 0) p.glow -= dt * 2.6;
      }

      var probability = Math.pow(Number(temp.value) / 100, 1.6) * (catalyst ? 0.55 : 0.12);
      probability *= 0.55 + ((Number(surface.value) || 3) - 1) * 0.22;

      for (i = 0; i < particles.length; i++) {
        for (var j = i + 1; j < particles.length; j++) {
          var a = particles[i];
          var b = particles[j];
          if (a.type !== "A" || b.type !== "A") continue;
          var dx = a.x - b.x;
          var dy = a.y - b.y;
          if (dx * dx + dy * dy > 121) continue;
          if (Math.random() > probability) continue;
          a.type = "B";
          b.type = "B";
          a.glow = 1;
          b.glow = 1;
          effectiveRecent.push(performance.now());
          /* ذره‌ها از هم فاصله بگیرند تا پشت‌سرهم واکنش ندهند */
          a.angle += Math.PI / 2;
          b.angle -= Math.PI / 2;
        }
      }

      if (countA() < 6) {
        for (i = 0; i < particles.length; i++) particles[i].type = "A";
      }
    }

    function report() {
      var now = performance.now();
      while (effectiveRecent.length && now - effectiveRecent[0] > 1500) effectiveRecent.shift();
      var collisionsPerSecond = Math.round((effectiveRecent.length / 1.5) * 10) / 10;
      var concValue = Number(conc.value) || 40;
      var tempFactor = Math.pow((Number(temp.value) || 25) / 25, 1.8);
      var surfaceFactor = 0.6 + ((Number(surface.value) || 3) - 1) * 0.25;
      var relative = clamp(tempFactor * (concValue / 40) * surfaceFactor * (catalyst ? 2.6 : 1), 0.05, 99);

      setText(out.temp, fa(Number(temp.value)) + " °C");
      setText(out.conc, fa(concValue) + " ذره");
      setText(out.surface, SURFACE_LABELS[(Number(surface.value) || 3) - 1] || "پودر");
      setText(out.rate, "×" + fa(Math.round(relative * 10) / 10));
      setText(out.collisions, fa(collisionsPerSecond));
      if (out.rateBar) out.rateBar.style.width = clamp(relative, 2, 100) + "%";
      if (out.note) {
        out.note.textContent =
          "دما " +
          fa(Number(temp.value)) +
          " درجه، " +
          fa(concValue) +
          " ذره در ظرف و سطح تماس " +
          (SURFACE_LABELS[(Number(surface.value) || 3) - 1] || "پودر") +
          (catalyst ? " با کاتالیزگر" : " بدون کاتالیزگر") +
          "؛ سرعت نسبی حدود ×" +
          fa(Math.round(relative * 10) / 10) +
          " حالت پایه است.";
      }
    }

    function loop(time) {
      if (!running) return;
      var width = canvas.clientWidth;
      var height = canvas.clientHeight;
      var dt = Math.min(0.05, Math.max(0.008, (time - lastTime) / 1000 || 0.016));
      lastTime = time;
      if (width && height) {
        step(reduced ? dt * 0.35 : dt, width, height);
        draw(width, height);
      }
      report();
      frame = window.requestAnimationFrame(loop);
    }

    function start() {
      if (running || reduced) return;
      running = true;
      lastTime = performance.now();
      frame = window.requestAnimationFrame(loop);
    }

    function stop() {
      running = false;
      if (frame) window.cancelAnimationFrame(frame);
      frame = null;
    }

    [temp, conc, surface].forEach(function (input) {
      if (!input) return;
      input.addEventListener("input", function () {
        resize();
        report();
      });
    });

    each(lab, "[data-cat]", function (btn) {
      btn.addEventListener("click", function () {
        catalyst = btn.getAttribute("data-cat") === "on";
        each(lab, "[data-cat]", function (b) {
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        report();
      });
    });

    window.addEventListener("resize", resize);
    resize();
    report();

    lab._jameStop = function () {
      stop();
      window.removeEventListener("resize", resize);
    };

    if (reduced) {
      draw(canvas.clientWidth, canvas.clientHeight);
      report();
      return;
    }

    if ("IntersectionObserver" in window) {
      var observer = new IntersectionObserver(
        function (entries) {
          for (var i = 0; i < entries.length; i++) {
            if (entries[i].isIntersecting) start();
            else stop();
          }
        },
        { threshold: 0.15 }
      );
      observer.observe(lab);
      lab._jameObserver = observer;
    } else {
      start();
    }
  }

  /* ------------------------------------------------------------------ */
  /* ۷) بشقاب غذا                                                       */
  /* ------------------------------------------------------------------ */

  var FOODS = [
    { key: "bread", name: "نان سنگک (۱۰۰ گرم)", kcal: 250, group: "کربوهیدرات" },
    { key: "rice", name: "برنج پخته (۲۰۰ گرم)", kcal: 260, group: "کربوهیدرات" },
    { key: "chicken", name: "مرغ پخته (۱۰۰ گرم)", kcal: 165, group: "پروتئین" },
    { key: "egg", name: "تخم‌مرغ (۵۰ گرم)", kcal: 70, group: "پروتئین" },
    { key: "cheese", name: "پنیر (۳۰ گرم)", kcal: 100, group: "پروتئین و چربی" },
    { key: "oil", name: "روغن زیتون (۱۰ گرم)", kcal: 90, group: "چربی" },
    { key: "apple", name: "سیب (۱۵۰ گرم)", kcal: 80, group: "میوه" },
    { key: "dates", name: "خرما (۳۰ گرم)", kcal: 85, group: "کربوهیدرات" },
    { key: "soda", name: "نوشابه (۳۳۰ میلی‌لیتر)", kcal: 140, group: "قند افزوده" }
  ];

  function setupFood(lab) {
    var list = pick(lab, '[data-out="foodList"]');
    if (!list) return;
    var out = {
      kj: pick(lab, '[data-out="foodKj"]'),
      kcal: pick(lab, '[data-out="foodKcal"]'),
      pct: pick(lab, '[data-out="foodPct"]'),
      bar: pick(lab, '[data-out="foodBar"]'),
      bars: pick(lab, '[data-out="foodBars"]'),
      note: pick(lab, '[data-out="foodNote"]')
    };
    var selected = { bread: true, cheese: true, apple: true, oil: true };
    var DAILY_KCAL = 2000;

    list.innerHTML = FOODS.map(function (food, index) {
      return (
        '<label class="jame-opt" style="cursor:pointer;margin-bottom:0.4rem">' +
        '<input type="checkbox" data-food="' +
        food.key +
        '"' +
        (selected[food.key] ? " checked" : "") +
        ' aria-label="' +
        food.name +
        '">' +
        '<span class="jame-opt__key">' +
        fa(index + 1) +
        "</span>" +
        "<span>" +
        food.name +
        ' <span style="opacity:0.65">· ' +
        food.group +
        " · " +
        fa(food.kcal) +
        " kcal</span></span></label>"
      );
    }).join("");

    function render() {
      var totalKcal = 0;
      var active = [];
      for (var i = 0; i < FOODS.length; i++) {
        if (selected[FOODS[i].key]) {
          totalKcal += FOODS[i].kcal;
          active.push(FOODS[i]);
        }
      }
      var totalKj = totalKcal * 4.184;
      var pct = (totalKcal / DAILY_KCAL) * 100;

      setText(out.kj, fa(Math.round(totalKj)));
      setText(out.kcal, fa(totalKcal));
      setText(out.pct, fa(Math.round(pct)) + "٪");
      if (out.bar) out.bar.style.width = clamp(pct, 0, 100) + "%";

      if (out.bars) {
        var max = 0;
        for (var k = 0; k < active.length; k++) max = Math.max(max, active[k].kcal);
        out.bars.innerHTML = active.length
          ? active
              .map(function (food) {
                return (
                  '<div class="jame-bar"><span>' +
                  food.name.split(" (")[0] +
                  '</span><span class="jame-bar__track"><span class="jame-bar__fill" data-w="' +
                  clamp((food.kcal / max) * 100, 4, 100) +
                  '"></span></span><span class="jame-bar__value">' +
                  fa(Math.round(food.kcal * 4.184)) +
                  "</span></div>"
                );
              })
              .join("")
          : '<p class="jame-figure__caption">هیچ غذایی انتخاب نشده است.</p>';
        each(out.bars, ".jame-bar__fill", function (bar) {
          bar.style.width = (bar.getAttribute("data-w") || 0) + "%";
        });
      }

      if (out.note) {
        out.note.textContent = active.length
          ? "این وعده " +
            fa(Math.round(totalKj)) +
            " کیلوژول (" +
            fa(totalKcal) +
            " کیلوکالری) است، یعنی حدود " +
            fa(Math.round(pct)) +
            " درصد نیاز روزانه. " +
            (pct > 60 ? "سهم بزرگی از انرژی روز را گرفته است." : "برای یک وعده متعادل است.")
          : "برای محاسبه، دست‌کم یک غذا انتخاب کنید.";
      }
    }

    each(list, "[data-food]", function (input) {
      input.addEventListener("change", function () {
        selected[input.getAttribute("data-food")] = input.checked;
        render();
      });
    });
    render();
  }

  /* ------------------------------------------------------------------ */
  /* ۸) ردپای کربن                                                      */
  /* ------------------------------------------------------------------ */

  var CARBON = [
    { key: "beef", name: "گوشت گاو", value: 2700, note: "پرانرژی‌ترین و پرردپاترین؛ نشخوارکنندگان متان آزاد می‌کنند." },
    { key: "cheese", name: "پنیر", value: 850, note: "برای هر کیلوگرم پنیر حدود ۱۰ لیتر شیر لازم است." },
    { key: "chicken", name: "مرغ", value: 600, note: "کمتر از گوشت قرمز، ولی بیشتر از پروتئین گیاهی." },
    { key: "egg", name: "تخم‌مرغ", value: 450, note: "ردپای متوسط؛ به شکل محلی و تازه بهتر است." },
    { key: "rice", name: "برنج", value: 400, note: "کشت غرقابی، متان تولید می‌کند." },
    { key: "lentil", name: "عدس", value: 90, note: "پروتئین گیاهی با ردپای بسیار کم و تثبیت نیتروژن خاک." },
    { key: "bread", name: "نان", value: 130, note: "اگر دورریز نشود، ردپای کمی دارد." },
    { key: "potato", name: "سیب‌زمینی", value: 60, note: "کم‌آب و کم‌ردپا؛ نگهداری ساده." },
    { key: "apple", name: "سیب", value: 40, note: "فصلی و محلی باشد، بهتر است." }
  ];

  function setupCarbon(lab) {
    var bars = pick(lab, '[data-out="carbonBars"]');
    if (!bars) return;
    var out = {
      pickName: pick(lab, '[data-out="carbonPick"]'),
      pickValue: pick(lab, '[data-out="carbonValue"]'),
      note: pick(lab, '[data-out="carbonNote"]')
    };
    var current = "beef";
    var max = 0;
    for (var i = 0; i < CARBON.length; i++) max = Math.max(max, CARBON[i].value);

    function render() {
      bars.innerHTML = CARBON.map(function (item) {
        var active = item.key === current;
        return (
          '<button type="button" class="jame-bar" data-carbon="' +
          item.key +
          '" style="border:0;background:transparent;padding:0;cursor:pointer;width:100%;text-align:start;font-family:inherit">' +
          '<span style="color:' +
          (active ? "#fff" : "#c9b8e4") +
          '">' +
          item.name +
          '</span><span class="jame-bar__track"><span class="jame-bar__fill' +
          (active ? "" : " jame-bar__fill--alt") +
          '" data-w="' +
          clamp((item.value / max) * 100, 2, 100) +
          '"></span></span><span class="jame-bar__value">' +
          fa(item.value) +
          "</span></button>"
        );
      }).join("");

      each(bars, "[data-carbon]", function (btn) {
        btn.addEventListener("click", function () {
          current = btn.getAttribute("data-carbon");
          render();
        });
      });
      each(bars, ".jame-bar__fill", function (bar) {
        bar.style.width = (bar.getAttribute("data-w") || 0) + "%";
      });

      var item = CARBON[0];
      for (var k = 0; k < CARBON.length; k++) if (CARBON[k].key === current) item = CARBON[k];
      setText(out.pickName, item.name);
      setText(out.pickValue, fa(item.value));
      if (out.note) out.note.textContent = item.note;
    }

    render();
  }

  /* ------------------------------------------------------------------ */
  /* کوییز                                                             */
  /* ------------------------------------------------------------------ */

  function setupQuiz(root) {
    var quiz = pick(root, "[data-quiz]");
    if (!quiz) return;
    var scoreNode = pick(root, "[data-quiz-score]");
    var questions = quiz.querySelectorAll(".jame-q");
    var answered = [];
    var score = 0;

    function updateScore() {
      if (scoreNode) setText(scoreNode, "امتیاز: " + fa(score) + " از " + fa(questions.length));
    }

    for (var i = 0; i < questions.length; i++) {
      (function (question, index) {
        var answer = Number(question.getAttribute("data-answer"));
        var options = question.querySelectorAll(".jame-opt");
        var feedback = pick(question, ".jame-q__feedback");
        for (var j = 0; j < options.length; j++) {
          (function (option, position) {
            option.addEventListener("click", function () {
              if (answered[index]) return;
              answered[index] = true;
              for (var k = 0; k < options.length; k++) {
                options[k].disabled = true;
                if (k === answer) options[k].classList.add("is-correct");
              }
              if (position === answer) {
                score += 1;
                if (feedback) setText(feedback, "درست است. ✔");
              } else {
                option.classList.add("is-wrong");
                if (feedback) setText(feedback, "پاسخ درست با رنگ لیمویی مشخص شد؛ یک بار دیگر مرور کنید.");
              }
              updateScore();
            });
          })(options[j], j);
        }
      })(questions[i], i);
    }

    var resetBtn = pick(root, "[data-quiz-reset]");
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        score = 0;
        answered = [];
        updateScore();
        each(quiz, ".jame-opt", function (option) {
          option.disabled = false;
          option.classList.remove("is-correct", "is-wrong");
        });
        each(quiz, ".jame-q__feedback", function (node) {
          node.textContent = "";
        });
      });
    }
    updateScore();
  }

  /* ------------------------------------------------------------------ */
  /* پیشرفت، فهرست و تازه‌سازی                                          */
  /* ------------------------------------------------------------------ */

  function setupNavigation(root) {
    var sections = root.querySelectorAll("[data-jame-section]");
    if (!sections.length) return null;

    var navLinks = root.querySelectorAll(".jame-nav__link");
    var jumps = root.querySelectorAll("[data-jump]");
    var bar = pick(root, "[data-progress-bar]");
    var label = pick(root, "[data-progress-label]");
    var progressBox = pick(root, "[data-jame-progress]");

    function setActive(id) {
      for (var i = 0; i < navLinks.length; i++) {
        var href = navLinks[i].getAttribute("href") || "";
        if (href === "#" + id) navLinks[i].setAttribute("aria-current", "true");
        else navLinks[i].removeAttribute("aria-current");
      }
      for (var j = 0; j < jumps.length; j++) {
        if (jumps[j].getAttribute("data-jump") === id) jumps[j].setAttribute("aria-current", "true");
        else jumps[j].removeAttribute("aria-current");
      }
    }

    function onScroll() {
      var doc = document.documentElement;
      var scrollTop = window.pageYOffset || doc.scrollTop || 0;
      var first = sections[0];
      var last = sections[sections.length - 1];
      var start = first.getBoundingClientRect().top + scrollTop - 140;
      var end = last.getBoundingClientRect().top + scrollTop + last.offsetHeight - 200;
      var ratio = clamp((scrollTop - start) / Math.max(1, end - start), 0, 1);
      if (bar) bar.style.width = (ratio * 100).toFixed(1) + "%";
      if (label) {
        var active = null;
        for (var i = 0; i < sections.length; i++) {
          var rect = sections[i].getBoundingClientRect();
          if (rect.top <= 160) active = sections[i];
        }
        if (active) {
          var title = active.getAttribute("data-title") || "";
          var pos = 0;
          for (var k = 0; k < sections.length; k++) if (sections[k] === active) pos = k + 1;
          setText(label, "بخش " + fa(pos) + " از " + fa(sections.length) + " · " + title);
          setActive(active.id);
        }
      }
    }

    var ticking = false;
    function requestScroll() {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(function () {
        ticking = false;
        onScroll();
      });
    }

    window.addEventListener("scroll", requestScroll, { passive: true });
    window.addEventListener("resize", requestScroll);
    onScroll();

    for (var j = 0; j < jumps.length; j++) {
      (function (button) {
        button.addEventListener("click", function () {
          var target = document.getElementById(button.getAttribute("data-jump"));
          if (!target) return;
          var top = target.getBoundingClientRect().top + (window.pageYOffset || 0) - 90;
          window.scrollTo({ top: top, behavior: "smooth" });
        });
      })(jumps[j]);
    }

    if (progressBox && "IntersectionObserver" in window) {
      var spy = new IntersectionObserver(
        function (entries) {
          for (var i = 0; i < entries.length; i++) {
            if (entries[i].isIntersecting) setActive(entries[i].target.id);
          }
        },
        { rootMargin: "-45% 0px -45% 0px" }
      );
      for (var s = 0; s < sections.length; s++) spy.observe(sections[s]);
      return function () {
        spy.disconnect();
        window.removeEventListener("scroll", requestScroll);
        window.removeEventListener("resize", requestScroll);
      };
    }

    return function () {
      window.removeEventListener("scroll", requestScroll);
      window.removeEventListener("resize", requestScroll);
    };
  }

  function setupReveal(root) {
    var items = root.querySelectorAll(".jame-reveal");
    if (!items.length) return null;
    if (!("IntersectionObserver" in window) || document.documentElement.getAttribute("data-reduce-motion") === "true") {
      for (var i = 0; i < items.length; i++) items[i].classList.add("is-in");
      return null;
    }
    var observer = new IntersectionObserver(
      function (entries) {
        for (var i = 0; i < entries.length; i++) {
          if (entries[i].isIntersecting) {
            entries[i].target.classList.add("is-in");
            observer.unobserve(entries[i].target);
          }
        }
      },
      { rootMargin: "0px 0px -8% 0px", threshold: 0.05 }
    );
    for (var j = 0; j < items.length; j++) observer.observe(items[j]);
    return function () {
      observer.disconnect();
    };
  }

  /* ------------------------------------------------------------------ */
  /* حلقه‌های ویدیویی متحرک (webm)                                      */
  /* ------------------------------------------------------------------ */

  function setupLoops(root) {
    var loops = root.querySelectorAll("[data-jame-loop]");
    if (!loops.length) return null;
    var banners = [];
    var reduce =
      document.documentElement.getAttribute("data-reduce-motion") === "true" ||
      (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

    for (var i = 0; i < loops.length; i++) {
      var host = loops[i];
      var video = host.querySelector("video");
      if (!video) continue;
      video.muted = true;
      video.loop = true;
      video.playsInline = true;
      video.setAttribute("muted", "");
      video.setAttribute("playsinline", "");
      /* پوستر به‌عنوان پس‌زمینهٔ میزبان: برای reduce-motion و نسخهٔ بدون ویدیو */
      if (video.getAttribute("poster")) {
        host.style.setProperty("--jame-loop-poster", 'url("' + video.getAttribute("poster") + '")');
      }
      banners.push({ host: host, video: video, played: false });

      /* اگر مرورگر webm را نفهمد، پوستر می‌ماند — بدون پیام خطا */
      video.addEventListener("error", function (event) {
        var target = event.currentTarget;
        if (target) {
          target.setAttribute("data-loop-failed", "true");
          var box = target.closest ? target.closest("[data-jame-loop]") : null;
          if (box) box.setAttribute("data-loop-failed", "true");
        }
      });
      /* کلیک کاربر روی حلقه = پخش/توقف (دسترس‌پذیری) */
      (function (item) {
        item.host.addEventListener("click", function () {
          if (item.video.paused) {
            item.video.play().catch(function () {});
          } else {
            item.video.pause();
          }
        });
      })(banners[banners.length - 1]);
    }

    if (reduce) {
      for (var r = 0; r < banners.length; r++) banners[r].video.pause();
      return function () {};
    }

    function play(item) {
      if (item.video.getAttribute("data-loop-failed") === "true") return;
      var promise = item.video.play();
      if (promise && promise.catch) promise.catch(function () {});
    }

    if (!("IntersectionObserver" in window)) {
      for (var k = 0; k < banners.length; k++) play(banners[k]);
      return function () {
        for (var m = 0; m < banners.length; m++) banners[m].video.pause();
      };
    }

    var observer = new IntersectionObserver(
      function (entries) {
        for (var i = 0; i < entries.length; i++) {
          var video = entries[i].target.querySelector("video");
          if (!video) continue;
          if (entries[i].isIntersecting) {
            play({ video: video });
          } else {
            video.pause();
          }
        }
      },
      { rootMargin: "160px 0px", threshold: 0.1 }
    );
    for (var j = 0; j < banners.length; j++) observer.observe(banners[j].host);

    /* وقتی تب پنهان شد، پخش را نگه می‌داریم تا لپ‌تاپ/گوشی داغ نکند */
    function onVisibility() {
      for (var i = 0; i < banners.length; i++) {
        if (document.hidden) banners[i].video.pause();
        else if (banners[i].host.getBoundingClientRect().top < window.innerHeight) play(banners[i]);
      }
    }
    document.addEventListener("visibilitychange", onVisibility);

    return function () {
      observer.disconnect();
      document.removeEventListener("visibilitychange", onVisibility);
      for (var i = 0; i < banners.length; i++) banners[i].video.pause();
    };
  }

  /* ------------------------------------------------------------------ */
  /* راه‌اندازی و پاک‌سازی                                              */
  /* ------------------------------------------------------------------ */

  var cleanups = [];

  function destroy() {
    for (var i = cleanups.length - 1; i >= 0; i--) {
      try {
        cleanups[i]();
      } catch (_) {}
    }
    cleanups = [];
    var labs = document.querySelectorAll("[data-lab]");
    for (var j = 0; j < labs.length; j++) {
      if (labs[j]._jameStop) {
        try {
          labs[j]._jameStop();
        } catch (_) {}
      }
      if (labs[j]._jameObserver) {
        try {
          labs[j]._jameObserver.disconnect();
        } catch (_) {}
      }
    }
  }

  function init(root) {
    root = root || document;
    var host = root.querySelector("[data-jame]");
    if (!host) return;
    destroy();

    var labs = {
      calorimetry: setupCalorimetry,
      energy: setupEnergy,
      bonds: setupBonds,
      fuel: setupFuel,
      hess: setupHess,
      kinetics: setupKinetics,
      food: setupFood,
      carbon: setupCarbon
    };

    each(root, "[data-lab]", function (lab) {
      var name = lab.getAttribute("data-lab");
      if (lab.getAttribute("data-jame-ready") === "true") return;
      lab.setAttribute("data-jame-ready", "true");
      if (labs[name]) {
        try {
          labs[name](lab);
        } catch (error) {
          if (window.console && window.console.warn) window.console.warn("jame lab failed: " + name, error);
        }
      }
    });

    try {
      setupQuiz(root);
    } catch (error) {
      if (window.console && window.console.warn) window.console.warn("jame quiz failed", error);
    }

    var navCleanup = setupNavigation(host);
    if (navCleanup) cleanups.push(navCleanup);
    var revealCleanup = setupReveal(host);
    if (revealCleanup) cleanups.push(revealCleanup);
    var loopCleanup = setupLoops(host);
    if (loopCleanup) cleanups.push(loopCleanup);
  }

  window.JameUI = {
    init: init,
    destroy: destroy,
    version: "1.1.1"
  };
})();
