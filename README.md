# cli-anything-uprog

CLI-инструмент и MCP-сервер для управления программой **UProg** (НВП «Болид», ИСО «Орион») и файлами конфигураций `.cnu` в Windows — как **через ИИ-агента (MCP)**, так и **вручную через консоль (CLI)**.

---

## Что необходимо и достаточно

Для полной работы (через ИИ и вручную) нужны только:
- Windows 10 / 11
- Установленный **UProg** (`UProg.exe`) от НВП «Болид»
- **Python 3.12 или выше** и **Git**
- Среда с поддержкой MCP (например, **Kiro**) — *только если планируете управлять через ИИ*

Никаких дополнительных программ (Node.js и т.д.) ставить не нужно.

---

## Шаг 0. Подготовка Windows (сделать один раз)

Откройте командную строку (`cmd`) и установите Python 3.12 и Git:

```cmd
winget install -e --id Python.Python.3.12 && winget install -e --id Git.Git
```

> **ВАЖНО: После установки обязательно ЗАКРОЙТЕ и ОТКРОЙТЕ ЗАНОВО окно терминала (`cmd`), иначе команды `python` и `git` не заработают!**

*Подсказка:* если при вводе `python` открывается Microsoft Store, откройте меню **Пуск → «Управление псевдонимами выполнения приложений»** и отключите `python.exe` и `python3.exe`.

---

## Шаг 1. Установка `cli-anything-uprog`

В новом окне `cmd` выполните:

```cmd
python -m pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Эта команда ставит и CLI, и MCP-сервер.

---

## Шаг 2. Подключение к ИИ-клиенту (на примере Kiro)

Если вы хотите управлять `UProg` только вручную из консоли — этот шаг можно пропустить и сразу перейти к разделу **«Использование вручную через CLI»**.

**Kiro** — бесплатный редактор со встроенным ИИ-агентом.

1. Скачайте и установите Kiro с официального сайта **[kiro.dev](https://kiro.dev)**.
2. Выполните в `cmd` команду, чтобы получить готовый JSON с точным путём к вашему `python.exe`:

```cmd
python -m cli_anything.uprog.uprog_cli mcp-config
```

3. Вставьте полученный JSON в файл `C:\Users\<Ваше_Имя>\.kiro\settings\mcp.json` (если файла нет — создайте) и перезапустите Kiro.

*(Для других клиентов: **Cursor** — `.cursor/mcp.json`, **Claude Desktop** — `claude_desktop_config.json`, **Claude Code** — `claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp`, **Antigravity 2.0** — **Plugins → + Create** или отправьте JSON в чат агенту.)*

---

## Шаг 3. Проверка в чате ИИ

1. Запустите **UProg**.
2. Откройте **Kiro**, нажмите `Ctrl+Shift+L` и напишите:

> **«Проверь статус UProg и покажи доступные шаблоны .cnu»**

Агент сам вызовет `uprog_status` и `uprog_cnu_templates` и покажет результат.

---

## Возможности

- **`.cnu` без GUI:** шаблоны `BASED.CNU`, создание и чтение (`uprog_cnu_templates`, `uprog_cnu_create`, `uprog_cnu_read`).
- **Управление UProg:** запуск, открытие и сохранение файлов (`uprog_status`, `uprog_launch`, `uprog_open`, `uprog_save`).
- **Управление окном:** осмотр элементов, клики, ввод текста и клавиш, в том числе кириллицы и путей через буфер обмена (`uprog_inspect`, `uprog_click`, `uprog_set_text`, `uprog_type`, `uprog_read`, `uprog_keys`).
- **Встроенный справочник:** `uprog_guide`.

## Использование вручную через CLI

Все команды принимают флаг `--json` (для скриптов и агентов).

```powershell
cli-anything-uprog --json guide
cli-anything-uprog --json status
cli-anything-uprog --json launch

cli-anything-uprog --json cnu templates
cli-anything-uprog --json cnu create virtual_board.cnu --type 14 --address 1 --version 123
cli-anything-uprog --json cnu read virtual_board.cnu

cli-anything-uprog --json open "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json inspect
cli-anything-uprog --json double-click --name "COM1"
cli-anything-uprog --json type --enter "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json save "C:\Users\Public\virtual_board.cnu"
```