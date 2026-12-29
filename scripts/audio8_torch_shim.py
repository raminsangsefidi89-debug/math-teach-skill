"""پل سازگاری تورچ برای Audio8.

نسخه‌های تازه‌ی ``torch`` (۲٫۱۶ به بعد) نام‌های عمومی ``torch.jit.script`` و
هم‌خانواده‌هایش را از فضای نام ``torch.jit`` برداشته‌اند، ولی کد کدِکِ
Audio8 در زمان import از ``@torch.jit.script`` استفاده می‌کند و همین باعث
می‌شود ``load_codec`` با ``AttributeError`` بشکند و ویدیو بی‌صدا بماند.

این ماژول همان نام‌ها را از زیرماژول‌های خصوصی (``torch.jit._script`` و …)
برمی‌گرداند و سپس اسکریپت بالادست را دقیقاً مثل ``python script.py`` اجرا
می‌کند:

    python scripts/audio8_torch_shim.py vendor/Audio8-Persian-TTS/scripts/synthesize.py --model ...

اگر تورچ سالم باشد، هیچ کاری نمی‌کند و فقط اسکریپت را اجرا می‌کند.
"""

from __future__ import annotations

import importlib
import runpy
import sys
from pathlib import Path

# نام‌های عمومی که در تورچ‌های تازه حذف شده‌اند و معادل خصوصی‌شان
ALIASES = {
    "script": "_script",
    "export": "_export",
    "ignore": "_ignore",
    "unused": "_unused",
    "interface": "_InterfaceType",
    "InterfaceType": "_InterfaceType",
    "ScriptFunction": "_script",
    "ScriptModule": "_script",
}


def patch_torch() -> dict:
    """نام‌های گم‌شده‌ی ``torch.jit`` را برمی‌گرداند؛ گزارش وضعیت می‌دهد."""
    report: dict[str, str] = {}
    try:
        import torch  # noqa: F401
    except Exception as exc:  # pragma: no cover - تورچ نصب نیست
        return {"torch": f"import failed: {exc}"}
    report["version"] = str(getattr(torch, "__version__", "?"))
    jit = getattr(torch, "jit", None)
    if jit is None:  # pragma: no cover
        return {**report, "jit": "missing"}
    for public, private in ALIASES.items():
        if hasattr(jit, public):
            report[public] = "ok"
            continue
        value = None
        for source in (f"torch.jit.{private}", f"torch.jit._script", "torch.jit"):
            try:
                mod = importlib.import_module(source)
            except Exception:
                continue
            name = public if source != "torch.jit._script" else "script"
            value = getattr(mod, name, None)
            if value is not None:
                break
        if value is None:
            try:
                value = getattr(jit, private, None)
            except Exception:
                value = None
        if value is not None:
            setattr(jit, public, value)
            report[public] = f"patched<-{private}"
        else:
            report[public] = "missing"
    return report


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    report = patch_torch()
    if len(argv) < 1:
        print("[shim]", report)
        return 0
    if argv[0] in {"--report", "-r"}:
        print("[shim]", report)
        return 0
    script = Path(argv[0]).resolve()
    if not script.exists():
        print(f"[shim] script not found: {script}", file=sys.stderr)
        return 2
    print("[shim]", report, flush=True)
    sys.argv = [str(script), *argv[1:]]
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
