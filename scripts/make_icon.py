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


def draw_icon(size: int) -> QPixmap:
    """Иконка: бренд «UTF» крупно по центру."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

    rect = QRect(0, 0, size, size)
    radius = size * 0.225

    # Двухтоновый градиент: macOS Blue → Indigo
    grad = QLinearGradient(0, 0, 0, size)
    grad.setColorAt(0.0, QColor("#0A84FF"))
    grad.setColorAt(1.0, QColor("#3730A3"))
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    p.fillPath(path, grad)

    # Лёгкий блик сверху
    sheen = QLinearGradient(0, 0, 0, size * 0.45)
    sheen.setColorAt(0.0, QColor(255, 255, 255, 40))
    sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.fillPath(path, sheen)

    # Большое белое UTF по центру
    p.setPen(QColor("#FFFFFF"))
    f = QFont("Helvetica Neue")
    f.setWeight(QFont.Weight.Black)
    f.setPixelSize(int(size * 0.42))
    # Чуть сжать межсимвольный интервал, чтобы три буквы влезли красиво
    f.setStretch(95)
    p.setFont(f)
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
