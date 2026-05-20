"""Генерирует иконки приложения (assets/icon.icns + assets/icon.ico).

Запуск (из корня проекта, в venv):
    .venv/bin/python scripts/make_icon.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtWidgets import QApplication


def _pick_font(size_px: int) -> QFont:
    """Подбираем красивый системный шрифт с фолбэком."""
    for family in ("SF Pro Display", "SF Pro Text", "Inter",
                   "Helvetica Neue", "Helvetica", "Arial"):
        f = QFont(family)
        if QFont(family).exactMatch() or family in QFont(family).family():
            break
    else:
        f = QFont()
    f.setWeight(QFont.Weight.Bold)
    f.setPixelSize(size_px)
    f.setHintingPreference(QFont.HintingPreference.PreferFullHinting)
    return f


def draw_icon(size: int) -> QPixmap:
    """Иконка: «UTF» по центру с воздухом, на диагональном градиенте."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

    rect = QRect(0, 0, size, size)
    radius = size * 0.225

    # Диагональный градиент: индиго → ярко-синий (по диагонали)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#6366F1"))   # indigo-500
    grad.setColorAt(0.55, QColor("#3B82F6"))  # blue-500
    grad.setColorAt(1.0, QColor("#0EA5E9"))   # sky-500
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    p.fillPath(path, grad)

    # Тонкий верхний блик для объёма
    sheen = QLinearGradient(0, 0, 0, size * 0.55)
    sheen.setColorAt(0.0, QColor(255, 255, 255, 50))
    sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillPath(path, sheen)

    # Лёгкое нижнее затемнение (vignette) — для глубины
    dark = QLinearGradient(0, size * 0.6, 0, size)
    dark.setColorAt(0.0, QColor(0, 0, 0, 0))
    dark.setColorAt(1.0, QColor(0, 0, 0, 35))
    p.fillPath(path, dark)

    # «UTF» по центру: меньше размер ⇒ больше воздуха по краям
    f = _pick_font(int(size * 0.30))
    f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 96)
    p.setFont(f)
    p.setPen(QColor("#FFFFFF"))
    p.drawText(rect, Qt.AlignmentFlag.AlignCenter, "UTF")

    p.end()
    return pm


def build_iconset(out_iconset: Path) -> None:
    """Готовит .iconset с PNG-файлами всех нужных размеров для iconutil."""
    if out_iconset.exists():
        shutil.rmtree(out_iconset)
    out_iconset.mkdir(parents=True)

    sizes = [
        (16,   "icon_16x16.png"),
        (32,   "icon_16x16@2x.png"),
        (32,   "icon_32x32.png"),
        (64,   "icon_32x32@2x.png"),
        (128,  "icon_128x128.png"),
        (256,  "icon_128x128@2x.png"),
        (256,  "icon_256x256.png"),
        (512,  "icon_256x256@2x.png"),
        (512,  "icon_512x512.png"),
        (1024, "icon_512x512@2x.png"),
    ]
    for sz, name in sizes:
        pm = draw_icon(sz)
        pm.save(str(out_iconset / name), "PNG")
        print(f"  png {sz:>4}: {out_iconset / name}")


def make_icns(iconset_dir: Path, out_icns: Path) -> bool:
    if sys.platform != "darwin":
        print("  iconutil доступен только на macOS — пропускаю .icns")
        return False
    if shutil.which("iconutil") is None:
        print("  iconutil не найден — пропускаю .icns")
        return False
    cmd = ["iconutil", "-c", "icns", str(iconset_dir), "-o", str(out_icns)]
    subprocess.run(cmd, check=True)
    print(f"  icns: {out_icns}")
    return True


def make_ico(iconset_dir: Path, out_ico: Path) -> bool:
    try:
        from PIL import Image  # type: ignore[import-untyped]
    except ImportError:
        print("  Pillow не установлен — пропускаю .ico (pip install pillow)")
        return False
    # Берём самую большую PNG и даём Pillow самому сресайзить под нужные размеры.
    base = Image.open(iconset_dir / "icon_512x512.png").convert("RGBA")
    sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    base.save(out_ico, format="ICO", sizes=sizes)
    print(f"  ico:  {out_ico}")
    return True


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)  # noqa: F841

    project_root = Path(__file__).resolve().parent.parent
    assets = project_root / "assets"
    assets.mkdir(exist_ok=True)
    iconset = assets / "icon.iconset"

    print("Готовлю .iconset…")
    build_iconset(iconset)

    # Standalone runtime PNG (для setWindowIcon + datas в PyInstaller).
    # Этот файл коммитится в репозиторий, в отличие от папки iconset/.
    print("\nСохраняю assets/icon.png (512x512)…")
    draw_icon(512).save(str(assets / "icon.png"), "PNG")
    print(f"  png: {assets / 'icon.png'}")

    print("\nСоздаю .icns…")
    make_icns(iconset, assets / "icon.icns")

    print("\nСоздаю .ico…")
    make_ico(iconset, assets / "icon.ico")

    print("\nГотово. Файлы:")
    for p in sorted(assets.iterdir()):
        if p.is_file():
            print(f"  {p.relative_to(project_root)}  ({p.stat().st_size // 1024} КБ)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
