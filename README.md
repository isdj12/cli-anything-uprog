# cli-anything-uprog

Навык, CLI-инструмент (**CLI-Anything**) и встроенный **MCP-сервер** для полного управления программой **UProg (НВП «Болид», ИСО «Орион»)** и файлами конфигураций `.cnu` с помощью ИИ-агентов в Windows.

Пользователь просто устанавливает пакет, подключает MCP-сервер (или навык) в своём ИИ-клиенте (Antigravity, Claude Desktop, Claude Code, Cursor, Windsurf и др.) и пишет задачу обычным языком — нейросеть сама видит все инструменты `uprog_*`, встроенные инструкции и выполняет действия без написания сторонних скриптов.

## Требования

- Windows 10 / 11
- Установленный **UProg** (`UProg.exe`)
- Python 3.10+ (с галочкой `Add Python to PATH`)

## Установка

1. Установите пакет (включает CLI `cli-anything-uprog` и MCP-сервер `cli-anything-uprog-mcp`):

```powershell
pip install git+https://github.com/isdj12/cli-anything-uprog.git
```

2. *(Опционально)* Установите навык `SKILL.md` глобально для агентских CLI:

```powershell
npx skills add isdj12/cli-anything-uprog -g -y
```

## Подключение MCP-сервера

Сгенерируйте готовую конфигурацию с точным путём к вашему `python.exe`:

```powershell
python -m cli_anything.uprog.uprog_cli mcp-config
```

Добавьте выведенный блок в конфиг вашего ИИ-клиента (`mcp_config.json` в Antigravity, `claude_desktop_config.json` в Claude Desktop, `.cursor/mcp.json` в Cursor или `.mcp.json` в корне проекта):

```json
{
  "mcpServers": {
    "cli-anything-uprog": {
      "command": "python",
      "args": ["-m", "cli_anything.uprog.uprog_cli", "mcp"]
    }
  }
}
```

Для Claude Code подключение выполняется одной командой:

```powershell
claude mcp add cli-anything-uprog -- python -m cli_anything.uprog.uprog_cli mcp
```

### Инструменты MCP-сервера

После подключения нейросети сразу доступны типизированные инструменты и системные инструкции (`instructions`):
- `uprog_guide` — встроенный справочник сценариев работы с `UProg` и `.cnu`
- `uprog_cnu_templates`, `uprog_cnu_create`, `uprog_cnu_read` — мгновенная работа с шаблонами `BASED.CNU` и сборка/чтение `.cnu` без GUI
- `uprog_status`, `uprog_launch`, `uprog_open`, `uprog_save` — управление процессом `UProg.exe`, модальными диалогами и файлами
- `uprog_inspect`, `uprog_click`, `uprog_set_text`, `uprog_type`, `uprog_read`, `uprog_keys` — быстрый осмотр элементов окна (с ограничением глубины `--depth`) и надёжный ввод кириллицы/путей через буфер обмена

## Работа напрямую через CLI

Все те же операции доступны из терминала с флагом `--json`:

```powershell
cli-anything-uprog --json guide
cli-anything-uprog --json status
cli-anything-uprog --json launch

# Работа с .cnu и шаблонами BASED.CNU напрямую
cli-anything-uprog --json cnu templates
cli-anything-uprog --json cnu create virtual_board.cnu --type 14 --address 1 --version 123
cli-anything-uprog --json cnu read virtual_board.cnu

# Открытие/сохранение .cnu и управление окном UProg
cli-anything-uprog --json open "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json inspect
cli-anything-uprog --json double-click --name "COM1"
cli-anything-uprog --json type --enter "C:\Users\Public\virtual_board.cnu"
cli-anything-uprog --json save "C:\Users\Public\virtual_board.cnu"
```
