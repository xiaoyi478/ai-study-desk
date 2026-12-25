@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo 未找到 Python。请先安装 Python 3.9 或更高版本，安装时勾选 "Add Python to PATH"。
  echo 然后重新双击本文件。
  pause
  exit /b 1
)
python "tools\study.py" serve
echo.
echo 学习看板已停止。按任意键关闭窗口。
pause >nul
