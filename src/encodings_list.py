"""Список поддерживаемых кодировок и BOM-маркеров."""

UTF8_BOM = b"\xef\xbb\xbf"
UTF16_LE_BOM = b"\xff\xfe"
UTF16_BE_BOM = b"\xfe\xff"
UTF32_LE_BOM = b"\xff\xfe\x00\x00"
UTF32_BE_BOM = b"\x00\x00\xfe\xff"

# Логическое имя -> (Python codec, BOM bytes to prepend on write, label)
SUPPORTED_ENCODINGS = {
    "UTF-8":         ("utf-8",        b"",            "UTF-8 (без BOM)"),
    "UTF-8-BOM":     ("utf-8",        UTF8_BOM,       "UTF-8 с BOM"),
    "UTF-16 LE":     ("utf-16-le",    UTF16_LE_BOM,   "UTF-16 LE (с BOM)"),
    "UTF-16 BE":     ("utf-16-be",    UTF16_BE_BOM,   "UTF-16 BE (с BOM)"),
    "Windows-1251":  ("cp1251",       b"",            "Windows-1251 (кириллица)"),
    "Windows-1252":  ("cp1252",       b"",            "Windows-1252 (Western)"),
    "KOI8-R":        ("koi8-r",       b"",            "KOI8-R"),
    "CP866":         ("cp866",        b"",            "CP866 (DOS кириллица)"),
    "ASCII":         ("ascii",        b"",            "ASCII"),
    "ISO-8859-1":    ("iso-8859-1",   b"",            "ISO-8859-1 (Latin-1)"),
    "ISO-8859-5":    ("iso-8859-5",   b"",            "ISO-8859-5 (кириллица)"),
}

ENCODING_LABELS = [name for name in SUPPORTED_ENCODINGS]


# Цвета для «чипов» в дереве. Семейство группирует по категориям:
# зелёные — UTF, оранжевые — кириллические однобайтовые, серые — низкий приоритет.
ENCODING_COLORS: dict[str, str] = {
    "UTF-8":         "#16a34a",  # зелёный
    "UTF-8-BOM":     "#2563eb",  # синий
    "UTF-16 LE":     "#0891b2",  # циан
    "UTF-16 BE":     "#0891b2",
    "Windows-1251":  "#ea580c",  # оранжевый
    "Windows-1252":  "#ca8a04",  # янтарный
    "KOI8-R":        "#dc2626",  # красно-оранжевый
    "CP866":         "#b91c1c",  # красный
    "ASCII":         "#6b7280",  # серый
    "ISO-8859-1":    "#9333ea",  # фиолетовый
    "ISO-8859-5":    "#9333ea",
}


def encoding_color(name: str) -> str:
    return ENCODING_COLORS.get(name, "#6b7280")

