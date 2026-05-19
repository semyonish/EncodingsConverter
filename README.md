# EncodingsConverter

Кроссплатформенное настольное приложение для пакетной конвертации кодировок текстовых файлов. Сканирует папку, определяет кодировку каждого файла (включая UTF-8 with BOM), и конвертирует выбранные в нужную целевую кодировку.

<img src="assets/icon.iconset/icon_256x256.png" alt="UTF" width="128" />

## Возможности

- Рекурсивный обход директорий с фильтром по расширениям или регулярному выражению
- Автоматическое определение кодировки (BOM-маркеры + [charset-normalizer](https://github.com/jawah/charset-normalizer))
- Поддерживаемые кодировки: UTF-8, UTF-8-BOM, UTF-16 LE/BE, Windows-1251, Windows-1252, KOI8-R, CP866, ASCII, ISO-8859-1, ISO-8859-5
- Дерево файлов с цветными чипами кодировок и кликабельным фильтром
- Параллельная обработка (ThreadPoolExecutor), отзывчивый UI с батчингом сигналов
- Drag-and-drop папки, недавние папки, поиск по дереву (просто начни печатать)
- Preflight перед конвертацией: проверка, что все символы выразимы в целевой кодировке
- Резервная копия оригинала рядом с файлом (`.bak`), атомарная запись
- macOS hotkeys: ⌘O / ⌘R / ⌘F / ⌘A / ⌘⏎ (вызов справки — ⌘?)
- Светлый Finder-стиль UI на PySide6

## Принцип работы

```
┌────────────┐   walk + filter   ┌────────────┐   detect     ┌────────────┐
│  Папка     │ ───────────────▶  │  Сканер    │ ───────────▶ │ Детектор    │
└────────────┘                   └────────────┘   (parallel) └─────┬──────┘
                                                                   │
                                       chips, фильтр, UI ◀─────────┤
                                                                   ▼
                                        выбор файлов ───────▶  Preflight
                                                                   │
                                                          loss? ───┤
                                                                   ▼
                                                          ┌────────────┐
                                                          │ Конвертер  │ → файл + .bak
                                                          └────────────┘
```

1. **Скан** ([src/scanner.py](src/scanner.py)) — `os.walk` от выбранного корня с применением фильтра (список расширений через запятую либо регулярка). Стримит пути по мере обнаружения.
2. **Детект** ([src/detector.py](src/detector.py)) — для каждого файла читаются первые 256 КБ:
   - сначала проверяются BOM-маркеры (UTF-8/16/32 BOM, UTF-16 LE/BE);
   - затем эвристика «бинарь» по доле нулевых байт;
   - иначе `charset_normalizer.from_bytes()` со скорингом по «хаосу».
3. **Дерево** ([src/main.py](src/main.py)) — батч-вставка по 100 файлов (или каждые 100 мс) с `setUpdatesEnabled(False)`, чтобы не лагать на больших папках. Чипы кодировок в верхней панели кликабельные — фильтруют дерево по выбранной кодировке.
4. **Preflight** — при нажатии «Конвертировать» проверяется, можно ли каждый символ источника выразить в целевой кодировке. Если есть потери — модальный диалог с примерами проблемных символов и предложением «конвертировать только безопасные».
5. **Конверсия** ([src/converter.py](src/converter.py)) — BOM удаляется, контент декодируется в Unicode, перекодируется в целевую кодировку, BOM добавляется при необходимости. Запись атомарная: сначала рядом создаётся `.tmp.enc`, потом `replace()`. Оригинал сохраняется как `имя.расширение.bak`.

Параллелизм везде через `ThreadPoolExecutor`; число потоков настраивается, по умолчанию `min(8, cpu // 2)`.

## Запуск из исходников

Требуется Python 3.10+ (тестировалось на 3.13).

```bash
git clone https://github.com/semyonish/EncodingsConverter.git
cd EncodingsConverter

python3 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m src.main
```

## Сборка автономного приложения

Используется PyInstaller; готовый spec — [`EncoderConversion.spec`](EncoderConversion.spec).

### macOS

```bash
./build.sh
# результат: dist/EncoderConversion.app
open dist/EncoderConversion.app
```

Под капотом:
- ставит зависимости из `requirements-dev.txt` (включая `pyinstaller`),
- чистит `build/` и `dist/`,
- собирает `.app` с иконкой `assets/icon.icns` и идентификатором `com.encoderconversion.app`,
- universal2-сборка (arm64 + x86_64) тянется автоматически из колёс PySide6.

### Windows

```cmd
build.bat
REM результат: dist\EncoderConversion\EncoderConversion.exe
```

Требуется установленный Python 3.10+ и Visual C++ Redistributable (обычно уже стоит). PyInstaller подхватит иконку `assets/icon.ico`.

### Linux

Готового скрипта нет, но всё работает:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pyinstaller --clean --noconfirm EncoderConversion.spec
# результат: dist/EncoderConversion/EncoderConversion
```

PySide6 на Linux требует системных Qt-зависимостей (xcb и т.д.); обычно ставятся с пакетом `qt6-base-dev` или эквивалентом дистрибутива.

### Регенерация иконок

Если меняешь дизайн иконки в [`scripts/make_icon.py`](scripts/make_icon.py), пересобери все размеры:

```bash
python scripts/make_icon.py
```

Скрипт генерирует `assets/icon.iconset/*.png`, затем `iconutil` собирает `icon.icns` (только macOS), а Pillow — `icon.ico` для Windows.

## Структура проекта

```
src/
  main.py           — GUI, воркеры, обработка ввода
  scanner.py        — обход директорий с фильтром
  detector.py       — определение кодировки (BOM + charset-normalizer)
  converter.py      — декодирование/кодирование, BOM, бэкап, атомарная запись
  encodings_list.py — список поддерживаемых кодировок + цвета для чипов
scripts/
  make_icon.py      — генератор иконок (PNG → ICNS/ICO)
assets/             — иконки приложения
run.py              — точка входа для PyInstaller
EncoderConversion.spec — spec PyInstaller (mac + win + linux)
requirements*.txt   — runtime и dev зависимости
build.sh / build.bat — сборочные скрипты
```

## Горячие клавиши

| Клавиша            | Действие                                  |
|--------------------|--------------------------------------------|
| ⌘O                 | Выбрать папку                              |
| ⌘R                 | Сканировать                                |
| ⌘F                 | Фокус на маску фильтра                     |
| ⌘A                 | Отметить все файлы                         |
| ⌘⇧A                | Снять выделение                            |
| ⌘⏎                 | Запустить конвертацию                      |
| ⌘?                 | Справка по горячим клавишам                |
| ⇧↑ / ⇧↓            | Переключить чекбокс + перейти к соседу     |
| (любая буква)      | Поиск по дереву (Esc — сброс)              |
| Двойной клик       | Сменить исходную кодировку файла           |

## Лицензия

MIT.
