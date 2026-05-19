"""Определение кодировки файла. Сначала BOM, потом charset-normalizer."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from charset_normalizer import from_bytes

from .encodings_list import (
    UTF8_BOM,
    UTF16_BE_BOM,
    UTF16_LE_BOM,
    UTF32_BE_BOM,
    UTF32_LE_BOM,
)

# Сколько байт читать для определения. Для крупных файлов этого достаточно.
SAMPLE_SIZE = 256 * 1024
# доля \x00 в выборке; UTF-16/32 без BOM сюда тоже попадают, но это редкий случай
BINARY_NULL_THRESHOLD = 0.001


@dataclass
class DetectionResult:
    encoding: str | None       # логическое имя из SUPPORTED_ENCODINGS, либо None
    raw_encoding: str | None   # сырой codec, который вернул detector
    confidence: float          # 0..1
    has_bom: bool
    is_binary: bool
    error: str | None = None


def _bom_match(sample: bytes) -> str | None:
    if sample.startswith(UTF32_LE_BOM):
        return "UTF-32 LE"
    if sample.startswith(UTF32_BE_BOM):
        return "UTF-32 BE"
    if sample.startswith(UTF8_BOM):
        return "UTF-8-BOM"
    if sample.startswith(UTF16_LE_BOM):
        return "UTF-16 LE"
    if sample.startswith(UTF16_BE_BOM):
        return "UTF-16 BE"
    return None


_RAW_TO_LOGICAL = {
    "utf_8": "UTF-8",
    "utf-8": "UTF-8",
    "ascii": "ASCII",
    "cp1251": "Windows-1251",
    "windows-1251": "Windows-1251",
    "cp1252": "Windows-1252",
    "windows-1252": "Windows-1252",
    "koi8_r": "KOI8-R",
    "koi8-r": "KOI8-R",
    "cp866": "CP866",
    "iso8859_1": "ISO-8859-1",
    "iso-8859-1": "ISO-8859-1",
    "latin_1": "ISO-8859-1",
    "iso8859_5": "ISO-8859-5",
    "iso-8859-5": "ISO-8859-5",
    "utf_16_le": "UTF-16 LE",
    "utf_16_be": "UTF-16 BE",
}


def _normalize_raw(raw: str) -> str | None:
    key = raw.lower().replace("-", "_").replace(" ", "_")
    return _RAW_TO_LOGICAL.get(key) or _RAW_TO_LOGICAL.get(raw.lower())


def detect_file(path: Path) -> DetectionResult:
    try:
        with path.open("rb") as f:
            sample = f.read(SAMPLE_SIZE)
    except OSError as e:
        return DetectionResult(None, None, 0.0, False, False, error=str(e))

    if not sample:
        return DetectionResult("ASCII", "ascii", 1.0, False, False)

    bom_hit = _bom_match(sample)
    if bom_hit:
        return DetectionResult(bom_hit, bom_hit, 1.0, True, False)

    # Эвристика «бинарь»: высокая доля \x00 говорит, что это не текст.
    nulls = sample.count(b"\x00")
    if nulls / len(sample) > BINARY_NULL_THRESHOLD:
        return DetectionResult(None, None, 0.0, False, True)

    matches = from_bytes(sample)
    best = matches.best()
    if best is None:
        return DetectionResult(None, None, 0.0, False, False, error="не удалось определить кодировку")

    raw = best.encoding
    logical = _normalize_raw(raw) or raw  # покажем сырое имя если не маппится
    # confidence у charset-normalizer хранится как chaos (хаос); инвертируем
    confidence = max(0.0, 1.0 - float(best.chaos))
    return DetectionResult(logical, raw, confidence, False, False)
