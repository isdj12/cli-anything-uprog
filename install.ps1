# install.ps1: установка cli-anything-uprog и подключение к ИИ-клиентам
# Запуск: powershell -ExecutionPolicy Bypass -File .\install.ps1

$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

function Step($t) { Write-Host "`n==> $t" -ForegroundColor Cyan }
function Fail($t) { Write-Host "ОШИБКА: $t" -ForegroundColor Red; exit 1 }

# 1. Python
Step "Проверка Python"
$pyOk = $null
try { $pyOk = & python -c "import sys; print(int(sys.version_info >= (3,10)))" 2>$null } catch {}
if ($pyOk -ne "1") {
    Fail "Python 3.10+ не найден. Установите его с python.org (галочка 'Add Python to PATH') и запустите скрипт снова."
}
$pyExe = (& python -c "import sys; print(sys.executable)").Trim()
Write-Host "Python: $pyExe"

# 2. Git
Step "Проверка Git"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Fail "Git не найден. Установите его с git-scm.com и запустите скрипт снова."
}

# 3. Установка пакета
Step "Установка пакета cli-anything-uprog"
& python -m pip install --upgrade git+https://github.com/isdj12/cli-anything-uprog.git
if ($LASTEXITCODE -ne 0) { Fail "Не удалось установить пакет (см. сообщения выше)." }

# 4. Подключение к клиентам с конфиг-файлами
Step "Подключение к ИИ-клиентам"
$script = @'
import json, os, shutil, sys
from pathlib import Path

entry = {"command": sys.executable, "args": ["-m", "cli_anything.uprog.uprog_cli", "mcp"]}
home = Path.home()
appdata = os.environ.get("APPDATA")
clients = {
    "Claude Desktop": (Path(appdata) / "Claude" / "claude_desktop_config.json") if appdata else None,
    "Cursor": home / ".cursor" / "mcp.json",
    "Windsurf": home / ".codeium" / "windsurf" / "mcp_config.json",
}
for name, path in clients.items():
    if path is None or not path.parent.exists():
        print(f"  - {name}: не найден, пропуск")
        continue
    try:
        data = {}
        if path.exists():
            text = path.read_text(encoding="utf-8-sig").strip()
            data = json.loads(text) if text else {}
            shutil.copy(path, str(path) + ".bak")
        data.setdefault("mcpServers", {})["cli-anything-uprog"] = entry
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  + {name}: готово ({path})")
    except Exception as e:
        print(f"  ! {name}: не удалось ({e}). Добавьте вручную.")
'@
$tmp = Join-Path $env:TEMP "uprog_mcp_setup.py"
Set-Content -Path $tmp -Value $script -Encoding UTF8
& python $tmp
Remove-Item $tmp -ErrorAction SilentlyContinue

# 5. Claude Code
if (Get-Command claude -ErrorAction SilentlyContinue) {
    & claude mcp add cli-anything-uprog -- $pyExe -m cli_anything.uprog.uprog_cli mcp
    if ($LASTEXITCODE -eq 0) { Write-Host "  + Claude Code: готово" -ForegroundColor Green }
    else { Write-Host "  ! Claude Code: не удалось (возможно, уже добавлен)" -ForegroundColor Yellow }
} else {
    Write-Host "  - Claude Code: не найден, пропуск"
}

# 6. Проверка
Step "Проверка работы"
& python -m cli_anything.uprog.uprog_cli --json guide *> $null
if ($LASTEXITCODE -eq 0) { Write-Host "Пакет работает." -ForegroundColor Green }
else { Write-Host "Пакет установлен, но проверка не прошла. Запустите вручную: python -m cli_anything.uprog.uprog_cli --json guide" -ForegroundColor Yellow }

Write-Host "`nГотово. Полностью перезапустите ваш ИИ-клиент и напишите ему: 'Какие у тебя есть инструменты uprog?'" -ForegroundColor Green
Write-Host "Antigravity и другие клиенты скрипт не настраивает: см. README (команда mcp-config)."
