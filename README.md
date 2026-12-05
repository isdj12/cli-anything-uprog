# cli-anything-uprog

Навык и CLI-инструмент (**CLI-Anything**) для полного управления программой **UProg (НВП «Болид», ИСО «Орион»)** и файлами конфигураций `.cnu` через командную строку и ИИ-агентов в Windows.

Все операции — от генерации виртуальных плат `.cnu` по шаблонам `BASED.CNU` до подключения по COM-порту и настройки приборов в окне `UProg.exe` — выполняются напрямую через единый CLI без сторонних скриптов.

## Требования

- Windows 10 / 11
- Установленный **UProg** (`UProg.exe`)
- Python 3.10+ (с галочкой `Add Python to PATH`)
- Node.js (опционально, для установки навыка через `npx`)

## Установка

1. Подключите навык к вашему ИИ-агенту:

```powershell
npx skills add isdj12/cli-anything-uprog -g -y
```

2. Установите CLI-пакет:

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

## Основные команды CLI

Все команды поддерживают флаг `--json` для машиночитаемого вывода:

```powershell
# Статус и запуск UProg.exe
cli-anything-uprog --json status
cli-anything-uprog --json launch

# Прямая работа с конфигурациями .cnu и базой шаблонов BASED.CNU
cli-anything-uprog --json cnu templates
cli-anything-uprog --json cnu create virtual_board.cnu --type 14 --address 1 --version 123
cli-anything-uprog --json cnu read virtual_board.cnu

# Открытие и сохранение .cnu в окне UProg (с поддержкой кириллицы в путях)
cli-anything-uprog --json open "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json save "C:\Users\Public\virtual_board.cnu"

# Быстрый осмотр элементов окна (ограничение глубины --depth 4 без зависаний)
cli-anything-uprog --json inspect

# Клики, чтение и ввод текста (включая кириллицу через буфер обмена)
cli-anything-uprog --json double-click --name "COM1"
cli-anything-uprog --json click --index 5
cli-anything-uprog --json set-text --index 12 "1"
cli-anything-uprog --json type --enter "Текст на русском или C:\путь\к\файлу.cnu"
cli-anything-uprog --json keys "{ENTER}"
```
