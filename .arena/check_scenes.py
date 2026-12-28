"""تشخیص صحنه‌های Manim را شبیه‌سازی می‌کند تا مطمئن شویم هر فایل دقیقاً یک صحنه دارد."""
import importlib.util
import inspect
import sys
import types
from pathlib import Path


class Scene:
    def __init__(self, *a, **k):
        pass


class _Config:
    background_color = "#000000"
    frame_width = 14.22
    frame_height = 8.0
    output_file = None
    write_all = False


manim = types.ModuleType("manim")
manim.Scene = Scene
manim.config = _Config()
for name in [
    "Text", "RoundedRectangle", "Dot", "VGroup", "Line", "ImageMobject",
    "FadeIn", "FadeOut", "Create", "Write", "GrowFromCenter", "LaggedStart",
    "Group", "Rectangle", "Circle", "Square", "MathTex",
]:
    setattr(manim, name, type(name, (), {}))
for name, val in [("UP", 1), ("DOWN", 2), ("LEFT", 3), ("RIGHT", 4)]:
    setattr(manim, name, val)
manim.smooth = lambda t: t
sys.modules["manim"] = manim

LESSONS = Path("video/lessons")
ok = True
for scenes_file in sorted(LESSONS.glob("chem11-ch1-*/scenes.py")):
    spec = importlib.util.spec_from_file_location(scenes_file.parent.name.replace("-", "_"), scenes_file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    # شیوهٔ اول: فیلتر با __module__
    filtered = [
        obj
        for _, obj in inspect.getmembers(module)
        if inspect.isclass(obj) and issubclass(obj, Scene) and obj is not Scene
        and getattr(obj, "__module__", "") == module.__name__
    ]
    # شیوهٔ دوم: بدون فیلتر ماژول
    loose = [
        obj
        for _, obj in inspect.getmembers(module)
        if inspect.isclass(obj) and issubclass(obj, Scene) and obj is not Scene
    ]
    status = "ok  "
    if len(filtered) != 1 or len(loose) != 1:
        status = "FAIL"
        ok = False
    print(status, scenes_file.parent.name, "| filtered:", [c.__name__ for c in filtered], "| all:", [c.__name__ for c in loose])
sys.exit(0 if ok else 1)
