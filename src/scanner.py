"""Рекурсивный обход директории с фильтром."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


@dataclass(frozen=True)
class FilterSpec:
    pattern: str
    is_regex: bool

    def compile(self) -> re.Pattern[str] | None:
        if not self.pattern.strip():
            return None
        if self.is_regex:
            return re.compile(self.pattern)
        # Список расширений через запятую/пробел: "txt, md .py"
        exts = [
            e.strip().lstrip(".").lower()
            for e in re.split(r"[,\s]+", self.pattern)
            if e.strip()
        ]
        if not exts:
            return None
        alt = "|".join(re.escape(e) for e in exts)
        return re.compile(rf"\.({alt})$", re.IGNORECASE)


def scan(
    root: Path,
    flt: FilterSpec,
    recursive: bool = True,
    follow_symlinks: bool = False,
) -> Iterator[Path]:
    matcher = flt.compile()
    if recursive:
        walker = os.walk(root, followlinks=follow_symlinks)
        for dirpath, _dirnames, filenames in walker:
            for name in filenames:
                p = Path(dirpath) / name
                if matcher is None or matcher.search(str(p) if flt.is_regex else name):
                    yield p
    else:
        for entry in root.iterdir():
            if entry.is_file():
                if matcher is None or matcher.search(str(entry) if flt.is_regex else entry.name):
                    yield entry
