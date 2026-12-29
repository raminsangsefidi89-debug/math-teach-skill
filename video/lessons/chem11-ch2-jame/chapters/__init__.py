"""فصل‌های ویدیوی جامع فصل ۲ شیمی یازدهم.

هر ماژول یک ``CHAPTER`` دارد: کلید، نشان، عنوان و فهرست «ضرب‌ها». هر ضرب
یک تصویر تمام‌صفحه است با یک جملهٔ گویندگی؛ ترتیب ضرب‌ها همان ترتیب پخش است.
"""

from __future__ import annotations

from . import (
    ch01_intro,
    ch02_energy,
    ch03_heat,
    ch04_enthalpy,
    ch05_bonds,
    ch06_groups,
    ch07_hess,
    ch08_rate,
    ch09_enzyme,
    ch10_food,
    ch11_wrap,
)

CHAPTERS = [
    ch01_intro.CHAPTER,
    ch02_energy.CHAPTER,
    ch03_heat.CHAPTER,
    ch04_enthalpy.CHAPTER,
    ch05_bonds.CHAPTER,
    ch06_groups.CHAPTER,
    ch07_hess.CHAPTER,
    ch08_rate.CHAPTER,
    ch09_enzyme.CHAPTER,
    ch10_food.CHAPTER,
    ch11_wrap.CHAPTER,
]

__all__ = ["CHAPTERS"]
