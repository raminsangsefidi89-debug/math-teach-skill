"""سری فعالیت و واکنش جانشینی یک‌گانه

ویدیوی درس «سری فعالیت و واکنش جانشینی یک‌گانه» — شیمی ۲، پایهٔ یازدهم، فصل ۱.
متن صحنه‌ها در ``SPEC`` است و قالب مشترک، شش صحنهٔ استاندارد را می‌سازد.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chem11_scene_template import build_class  # noqa: E402

SPEC = {'badge': 'شیمی ۲ — فصل ۱: قدر هدایای زمینی را بدانیم · بخش ۱-۶: واکنش\u200cپذیری فلزها',
 'title': 'سری فعالیت و واکنش جانشینی یک\u200cگانه',
 'question': 'از کجا بفهمیم یک واکنش جانشینی رخ می\u200cدهد یا نه؟',
 'caption1': 'فلزها در از دست دادن الکترون یکسان نیستند.',
 'idea_title': 'سری فعالیت',
 'idea_lines': [('ترتیب: K > Na > Ca > Mg > Al > Zn > Fe > Cu.', 24),
                ('هرچه بالاتر، واکنش\u200cپذیرتر.', 26)],
 'idea_math': 'فلز بالاتر + نمک فلز پایین\u200cتر ← واکنش',
 'caption2': 'فلز بالاتر، جای فلز پایین\u200cتر را می\u200cگیرد.',
 'step1_title': 'مرز هیدروژن',
 'step1_label': 'واکنش با اسید رقیق',
 'step1_math': 'Zn + 2HCl → ZnCl₂ + H₂',
 'step1_note': 'مس پایین\u200cتر از هیدروژن است و با اسید رقیق گاز نمی\u200cدهد.',
 'caption3': 'مرز هیدروژن، پرتکرارترین پرسش آزمون است.',
 'step2_title': 'جانشینی در محلول',
 'step2_label': 'روی در مس(II) سولفات',
 'step2_math': 'Zn + CuSO₄ → ZnSO₄ + Cu',
 'step2_note': 'رنگ آبی محلول کم\u200cرنگ می\u200cشود و رسوب قرمز مس دیده می\u200cشود.',
 'caption4': 'این جابه\u200cجایی را با رنگ می\u200cشود دید.',
 'answer_title': 'قاعدهٔ کلیدی',
 'answer': 'فلز بالاتر، فلز پایین\u200cتر را بیرون می\u200cراند',
 'check_math': 'Cu + FeSO₄ → واکنش نمی\u200cدهد',
 'caption5': 'اگر جای دو فلز برعکس باشد، واکنشی رخ نمی\u200cدهد.',
 'general_title': 'چکیدهٔ بخش ۱-۶',
 'general_math': 'K > Na > Ca > Mg > Al > Zn > Fe > H > Cu > Ag > Au',
 'warnings': [('اشتباه رایج: نوشتن واکنش برای فلز پایین\u200cتر', 'RED'),
              ('معادلهٔ جانشینی را موازنه کن.', 'SIENNA'),
              ('طلا و پلاتین در طبیعت آزادند.', 'TEAL')],
 'caption6': 'پایان بخش ۱-۶: سری فعالیت.'}

Chem11Reactivity = build_class("Chem11Reactivity", SPEC)
