# cli-anything-uprog

CLI-инструмент и MCP-сервер для управления программой **UProg** (НВП «Болид», ИСО «Орион») и файлами конфигураций `.cnu` через ИИ-агентов в Windows.

Подключите сервер к ИИ-клиенту (Antigravity 2.0, Claude Code, Cursor, Claude Desktop) и пишите задачи обычным языком — нейросеть сама вызовет нужные инструменты `uprog_*`.

---

## Шаг 0. Подготовка Windows (сделать один раз)

Убедитесь, что у вас установлен **UProg** (`UProg.exe`) от НВП «Болид».

Откройте командную строку (`cmd`) и установите базовые программы одной командой:

```cmd
winget install -e --id Python.Python.3.12 && winget install -e --id Git.Git
```

*(Необязательно)* Если планируете ставить навык через `npx skills add`, также установите Node.js (для работы через MCP он **не требуется**):

```cmd
winget install -e --id OpenJS.NodeJS.LTS
```

> **ВАЖНО: После установки обязательно ЗАКРОЙТЕ и ОТКРОЙТЕ ЗАНОВО окно терминала (`cmd`), иначе команды `python` и `git` не заработают!**

*Подсказка:* если при вводе `python` открывается Microsoft Store, откройте меню **Пуск → «Управление псевдонимами выполнения приложений»** и отключите `python.exe` и `python3.exe`.

---

## Шаг 1. Установка

В новом окне `cmd` выполните:

```cmd
python -m pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

Эта команда ставит и CLI, и MCP-сервер.

*(Необязательно, нужен Node.js)* Установка навыка для агентских CLI:

```cmd
npx skills add isdj12/cli-anything-uprog -g -y
```

---

## Шаг 2. Подключение к ИИ-клиенту

Сначала получите готовый JSON-конфиг с точным полным путём к вашему `python.exe`:

```cmd
python -m cli_anything.uprog.uprog_cli mcp-config
```

Дальше подключите его к вашему клиенту:

- **Antigravity 2.0:** нажмите **Plugins → + Create** или просто отправьте сгенерированный JSON в чат агенту с просьбой создать локальный плагин и подключить этот MCP-сервер.
- **Claude Code:**
  ```cmd
  claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp
  ```
- **Cursor:** вставьте выведенный JSON в `.cursor/mcp.json`.
- **Claude Desktop:** вставьте выведенный JSON в `claude_desktop_config.json`.

---

## Шаг 3. Проверка

Откройте чат вашего ИИ-агента и отправьте тестовую фразу:

> **«Проверь статус UProg и покажи доступные шаблоны .cnu»**

Если всё настроено верно, агент сам вызовет `uprog_status` и `uprog_cnu_templates` и покажет результат.

---

## Возможности

- **`.cnu` без GUI:** шаблоны `BASED.CNU`, создание и чтение (`uprog_cnu_templates`, `uprog_cnu_create`, `uprog_cnu_read`).
- **Управление UProg:** запуск, открытие и сохранение файлов (`uprog_status`, `uprog_launch`, `uprog_open`, `uprog_save`).
- **Управление окном:** осмотр элементов, клики, ввод текста и клавиш, в том числе кириллицы и путей через буфер обмена (`uprog_inspect`, `uprog_click`, `uprog_set_text`, `uprog_type`, `uprog_read`, `uprog_keys`).
- **Встроенный справочник:** `uprog_guide`.

## Использование через CLI

Все команды принимают флаг `--json`.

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