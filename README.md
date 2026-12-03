# cli-anything-uprog

CLI-инструмент в стандарте **CLI-Anything** для управления программой **UProg (НВП «Болид», ИСО «Орион»)** в Windows — как человеком из терминала, так и ИИ-агентом.

## Требования

- Windows 10 / 11
- Установленный **UProg** (`UProg.exe`)
- Python 3.10+ (с галочкой `Add Python to PATH`)

## Установка

Установка напрямую с GitHub:

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Или через `pipx`:

```powershell
pipx install git+https://github.com/isdj12/cli-anything-uprog.git
```

### Подключить навык для ИИ-агента (`SKILL.md`)

```powershell
npx skills add isdj12/cli-anything-uprog -g -y
```

## Быстрый старт

```powershell
# Проверить, запущен ли UProg (или запустить его)
cli-anything-uprog status
cli-anything-uprog launch

# Показать видимые кнопки, вкладки и дерево (с --json для ИИ-агентов)
cli-anything-uprog --json inspect

# Нажать или дважды кликнуть по элементу по индексу или названию
cli-anything-uprog double-click --name "COM1"
cli-anything-uprog click --index 5

# Ввести текст в поле или отправить нажатие клавиш
cli-anything-uprog set-text --index 12 "1"
cli-anything-uprog keys "{ENTER}"
```

Запустите `cli-anything-uprog` без аргументов, чтобы войти в интерактивный режим REPL.
