/**
 * فهرست و اطلاعات درس‌های سایت آموزش ریاضی
 * برای افزودن هر درس جدید، یک مورد تازه به آرایه MATH_LESSONS اضافه کنید.
 */
(function () {
  "use strict";

  window.MATH_LESSONS = [
    {
      slug: "quadratic-vertex",
      file: "lessons/quadratic-vertex.html",
      title: "معادله درجه دوم و رأس سهمی",
      summary:
        "چطور یک معادله درجه دوم را به شکل رأس بنویسیم، مختصات رأس و ریشه‌ها را پیدا کنیم و اثر ضرایب را روی نمودار سهمی ببینیم.",
      topic: "جبر و توابع",
      grade: "پایه نهم و دهم",
      lessonType: "graphing",
      lessonTypeLabel: "نموداری و جبری",
      hasGraph: true,
      sections: ["explain", "steps", "graph", "practice", "tip"],
      tags: [
        "معادله درجه دوم",
        "سهمی",
        "رأس سهمی",
        "مربع کامل",
        "دستگاه مختصات",
        "ریاضی دهم"
      ],
      updatedAt: "۱۴۰۴/۱۰/۰۴"
    },
    {
      slug: "absolute-value-equations",
      file: "lessons/absolute-value-equations.html",
      title: "روش حل معادلات قدرمطلقی",
      summary:
        "قدر مطلق را تنها کن، علامت سمت راست را ببین، دو حالت بنویس و هر جواب را جاگذاری کن؛ با مثال‌های یک قدر مطلق، دو قدر مطلق برابر و جمع دو قدر مطلق.",
      topic: "جبر و توابع",
      grade: "پایه نهم و دهم",
      lessonType: "graphing",
      lessonTypeLabel: "نموداری و جبری",
      hasGraph: true,
      sections: ["explain", "graph", "steps", "tip", "practice"],
      tags: [
        "معادله قدرمطلقی",
        "قدر مطلق",
        "فاصله روی محور عددها",
        "دو حالت قدر مطلق",
        "جمع قدر مطلق‌ها",
        "ریاضی نهم",
        "ریاضی دهم"
      ],
      updatedAt: "۱۴۰۵/۱۰/۰۴"
    }
  ];
})();
