# cli-anything-uprog

CLI-инструмент и MCP-сервер для управления программой **UProg** (НВП «Болид», ИСО «Орион») и файлами конфигураций `.cnu` через ИИ-агентов в Windows.

Вы устанавливаете бесплатную среду с ИИ-агентом (например, **Kiro**), подключаете к ней этот инструмент и пишете задачи обычным языком — нейросеть сама нажимает нужные элементы в `UProg` и работает с `.cnu`.

---

## Шаг 0. Подготовка Windows (сделать один раз)

1. Убедитесь, что у вас установлен **UProg** (`UProg.exe`) от НВП «Болид».
2. Установите **Python 3.12 или выше** (минимум 3.12) и **Git**. Откройте командную строку (`cmd`) и выполните:

```cmd
winget install -e --id Python.Python.3.12 && winget install -e --id Git.Git
```

*(Необязательно)* Node.js нужен только для команды `npx skills add`; для работы через MCP он **не требуется**:

```cmd
winget install -e --id OpenJS.NodeJS.LTS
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

## Шаг 2. Установка среды с ИИ-агентом (на примере Kiro)

**Kiro** — это бесплатный редактор кода со встроенным ИИ-агентом, который умеет запускать инструменты и работать с вашим ПК.

1. **Скачайте и установите Kiro:** перейдите на официальный сайт **[kiro.dev](https://kiro.dev)**, скачайте установщик для Windows (`.exe`) и установите программу.
2. **Получите конфиг подключения:** выполните в `cmd` команду — она выведет готовый JSON с точным полным путём к вашему `python.exe`:

```cmd
python -m cli_anything.uprog.uprog_cli mcp-config
```

3. **Подключите инструмент к Kiro:**
   - Откройте файл `C:\Users\<Ваше_Имя>\.kiro\settings\mcp.json` (если файла нет — создайте его) и вставьте туда JSON, который вывела команда выше.
   - Перезапустите Kiro.

*(Если используете другой клиент: в **Cursor** вставьте этот JSON в `.cursor/mcp.json`, в **Claude Desktop** — в `claude_desktop_config.json`, в **Claude Code** — `claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp`, в **Antigravity 2.0** — **Plugins → + Create** или отправьте JSON в чат агенту.)*

---

## Шаг 3. Как работать и проверка

1. Запустите **UProg** на компьютере.
2. Откройте **Kiro**, нажмите `Ctrl+Shift+L` (открыть чат с ИИ) и напишите:

> **«Проверь статус UProg и покажи доступные шаблоны .cnu»**

Агент сам вызовет `uprog_status` и `uprog_cnu_templates` и выведет результат. Дальше можно давать любые задачи обычным языком (например: *«Открой UProg, посмотри дерево приборов и выбери COM1»*).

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