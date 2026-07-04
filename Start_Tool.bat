@echo off
chcp 65001 > nul
setlocal

rem ポータブルPythonのフォルダ名(パス)を自動検出・取得
for /d %%i in ("%~dp0python-*") do set "PYTHON_DIR=%%i"

if "%PYTHON_DIR%"=="" (
    echo [ERROR] python- から始まるフォルダが見つかりません。/ Python folder not found.
    echo フォルダ構造を確認してください。/ Please check the folder structure.
    pause
    exit /b
)

echo --------------------------------------------------
echo ポータブルPython環境を読み込んでいます...
echo Loading Portable Python Environment...
echo --------------------------------------------------

"%PYTHON_DIR%\python.exe" "%~dp0takeout_date_restorer.py"

echo.
echo 処理が終了しました。ウインドウを閉じるには何かキーを押してください。
echo Process finished. Press any key to close this window.
pause