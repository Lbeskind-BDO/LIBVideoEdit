@echo off
cd /d "%~dp0"
python -m pip install PySide6 pyinstaller imageio-ffmpeg || goto :err
python -c "import imageio_ffmpeg,shutil;shutil.copy(imageio_ffmpeg.get_ffmpeg_exe(),'ffmpeg.exe')" || goto :err
python -m PyInstaller --noconfirm --windowed --icon icon.ico --add-data "icon.ico;." --name LIBVideoEdit --add-binary "ffmpeg.exe;." --exclude-module PyQt5 app.py || goto :err
echo.
echo DONE: dist\LIBVideoEdit\LIBVideoEdit.exe
pause
exit /b 0
:err
echo FAILED
pause
exit /b 1
