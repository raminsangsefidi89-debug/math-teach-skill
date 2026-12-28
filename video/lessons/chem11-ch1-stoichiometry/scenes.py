"""استوکیومتری: حساب‌وکتاب واکنش‌ها

ویدیوی درس «استوکیومتری: حساب‌وکتاب واکنش‌ها» — شیمی ۲، پایهٔ یازدهم، فصل ۱.
متن صحنه‌ها در ``SPEC`` است و قالب مشترک، شش صحنهٔ استاندارد را می‌سازد.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chem11_scene_template import build_class  # noqa: E402

SPEC = {'badge': 'شیمی ۲ — فصل ۱: قدر هدایای زمینی را بدانیم · بخش ۱-۶: استوکیومتری',
 'title': 'استوکیومتری: حساب\u200cوکتاب واکنش\u200cها',
 'question': 'از ۸ گرم متان چند گرم آب به\u200cدست می\u200cآید؟',
 'caption1': 'هر محاسبهٔ کمی، از مول می\u200cگذرد.',
 'idea_title': 'مسیر سه\u200cگامی',
 'idea_lines': [('جرم ← مول ← نسبت مولی ← مول ← جرم.', 26), ('نسبت مولی از ضرایب معادله می\u200cآید.', 26)],
 'idea_math': 'n = m / M',
 'caption2': 'هرگز از جرم، مستقیم به جرم نرو.',
 'step1_title': 'گام اول و دوم',
 'step1_label': 'مول و نسبت',
 'step1_math': 'n(CH₄) = 8 ÷ 16 = 0.5 mol',
 'step1_note': 'CH₄ + 2O₂ → CO₂ + 2H₂O؛ پس دو برابر مول آب داریم.',
 'caption3': 'نسبت ضرایب، نسبت مول\u200cها است.',
 'step2_title': 'گام سوم',
 'step2_label': 'برگشت به جرم',
 'step2_math': 'm(H₂O) = 1 × 18 = 18 g',
 'step2_note': 'برای گاز در شرایط استاندارد، هر مول ۲۲٫۴ لیتر است.',
 'caption4': 'پاسخ مثال: هجده گرم آب.',
 'answer_title': 'نمونهٔ دوم',
 'answer': '2Al + 6HCl → 2AlCl₃ + 3H₂',
 'check_math': '54 g Al → 3 mol H₂ → 67.2 L',
 'caption5': 'همان مسیر، این بار با جرم مولی درست.',
 'general_title': 'چکیدهٔ بخش ۱-۶',
 'general_math': 'جرم ← مول ← نسبت ← مول ← جرم',
 'warnings': [('اشتباه رایج: نسبت\u200cگیری با جرم به\u200cجای مول', 'RED'),
              ('ضریب\u200cهای معادله را فراموش نکن.', 'SIENNA'),
              ('۲۲٫۴ فقط برای گاز در STP است.', 'TEAL')],
 'caption6': 'پایان بخش ۱-۶: استوکیومتری.'}

Chem11Stoichiometry = build_class("Chem11Stoichiometry", SPEC)
