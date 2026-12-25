@echo off
chcp 65001 >nul
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo 未找到 Python。请先安装 Python 3.9 或更高版本，安装时勾选 "Add Python to PATH"。
  pause
  exit /b 1
)
python "tools\study.py" today
echo.
echo 提示：双击「启动学习看板.bat」可以边看边打卡。
pause >nul
