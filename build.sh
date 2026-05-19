#!/usr/bin/env bash
# Сборка приложения для macOS через PyInstaller.
# Результат: dist/EncoderConversion.app
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "Создаю venv…"
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -r requirements-dev.txt

rm -rf build dist
pyinstaller --clean --noconfirm EncoderConversion.spec

echo
echo "Готово. Приложение собрано в: dist/EncoderConversion.app"
echo "Запуск: open dist/EncoderConversion.app"
