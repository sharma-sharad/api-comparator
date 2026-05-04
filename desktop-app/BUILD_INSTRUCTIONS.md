# Build Instructions for API Tester Desktop App

This guide explains how to package the CustomTkinter Python script into a standalone executable that can be distributed to users without requiring them to install Python.

## Prerequisites
1. Ensure all dependencies are installed in your virtual environment:
   ```bash
   pip install -r requirements.txt
   ```

## macOS (Creates a `.app` bundle)
Run the following command from this directory:
```bash
pyinstaller --noconfirm --onedir --windowed --name "API Tester" desktop_app.py
```
* **Output:** You will find `API Tester.app` in the `dist/` directory.

## Windows (Creates a `.exe` file)
Run the following command from a Windows command prompt or PowerShell within this directory:
```cmd
pyinstaller --noconfirm --onefile --windowed --name "API Tester" desktop_app.py
```
* **Output:** You will find `API Tester.exe` in the `dist/` directory.

> **Note on `--windowed`:** This flag ensures that no terminal/console window pops up in the background when the user launches the GUI app.
