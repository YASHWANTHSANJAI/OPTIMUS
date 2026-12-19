@echo off
rem Experimental: builds a single-folder Windows app with PyInstaller.
rem Run it from this folder in Command Prompt:  build_windows.bat
pip install pyinstaller
pyinstaller --noconfirm --name Optimus --windowed ^
  --collect-all kokoro_onnx --collect-all faster_whisper --collect-all sherpa_onnx ^
  --add-data "optimus_deck.py;." --add-data "fonts;fonts" --add-data "plugins;plugins" ^
  optimus.py
echo.
echo Done. The app is in dist\Optimus. Copy the Kokoro voice files next to Optimus.exe.
