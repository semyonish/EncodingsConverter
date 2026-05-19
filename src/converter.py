"""Конвертация файла из одной кодировки в другую с .bak бэкапом."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

from .encodings_list import (
    SUPPORTED_ENCODINGS,
    UTF8_BOM,
    UTF16_BE_BOM,
    UTF16_LE_BOM,
    UTF32_BE_BOM,
    UTF32_LE_BOM,
)

ALL_BOMS = (UTF32_LE_BOM, UTF32_BE_BOM, UTF8_BOM, UTF16_LE_BOM, UTF16_BE_BOM)


@dataclass
class ConversionResult:
    path: Path
    source_encoding: str
    target_encoding: str
    ok: bool
    backup_path: Path | None = None
    error: str | None = None


def _strip_bom(data: bytes) -> bytes:
    for bom in ALL_BOMS:
        if data.startswith(bom):
            return data[len(bom):]
    return data


def _resolve_codec(logical: str) -> tuple[str, bytes]:
    if logical not in SUPPORTED_ENCODINGS:
        raise ValueError(f"Неизвестная кодировка: {logical}")
    codec, bom, _label = SUPPORTED_ENCODINGS[logical]
    return codec, bom


def convert_file(
    path: Path,
    source: str,
    target: str,
    make_backup: bool = True,
) -> ConversionResult:
    try:
        src_codec, _ = _resolve_codec(source)
        tgt_codec, tgt_bom = _resolve_codec(target)
    except ValueError as e:
        return ConversionResult(path, source, target, False, error=str(e))

    try:
        raw = path.read_bytes()
    except OSError as e:
        return ConversionResult(path, source, target, False, error=f"чтение: {e}")

    stripped = _strip_bom(raw)

    try:
        text = stripped.decode(src_codec)
    except UnicodeDecodeError as e:
        return ConversionResult(path, source, target, False, error=f"декодирование {src_codec}: {e}")

    try:
        encoded = text.encode(tgt_codec)
    except UnicodeEncodeError as e:
        return ConversionResult(
            path, source, target, False,
            error=f"кодирование {tgt_codec}: символ {e.reason} на позиции {e.start}",
        )

    backup_path: Path | None = None
    if make_backup:
        backup_path = path.with_suffix(path.suffix + ".bak")
        # Если .bak уже есть — не перезаписываем существующий бэкап.
        if backup_path.exists():
            i = 1
            while True:
                candidate = path.with_suffix(path.suffix + f".bak.{i}")
                if not candidate.exists():
                    backup_path = candidate
                    break
                i += 1
        try:
            shutil.copy2(path, backup_path)
        except OSError as e:
            return ConversionResult(path, source, target, False, error=f"бэкап: {e}")

    try:
        # Атомарная запись: сначала во временный файл рядом, потом replace.
        tmp = path.with_suffix(path.suffix + ".tmp.enc")
        with tmp.open("wb") as f:
            if tgt_bom:
                f.write(tgt_bom)
            f.write(encoded)
        tmp.replace(path)
    except OSError as e:
        return ConversionResult(path, source, target, False, backup_path=backup_path, error=f"запись: {e}")

    return ConversionResult(path, source, target, True, backup_path=backup_path)
