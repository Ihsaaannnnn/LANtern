# LANtern Chat

LANtern Chat is a tiny local-network chatroom that works over the same Wi-Fi/LAN without needing the internet.

Open it on two computers, start hosting on one, enter that computer's local IP address on the other, and chat.

## Features

- Offline LAN chat using Python `socket`
- Background networking with `threading`
- Simple desktop interface with Tkinter
- Shows your local IP address for easy sharing
- Can be packaged into a Windows `.exe`

## Run From Source

Requires Python 3.10+.

```powershell
cd LANternChat
python app.py
```

## How To Chat

1. On computer A, open LANtern Chat and click **Host Room**.
2. Share the displayed local IP address with computer B.
3. On computer B, type computer A's IP address and click **Join Room**.
4. Type messages and press Enter or click **Send**.

Both computers must be on the same Wi-Fi or wired local network. If Windows Firewall asks for access, allow it for private networks.

## Build A Windows EXE

Install PyInstaller:

```powershell
python -m pip install pyinstaller
```

Build:

```powershell
pyinstaller --onefile --windowed --name LANternChat app.py
```

The `.exe` will be created at:

```text
dist\LANternChat.exe
```

You can also run:

```powershell
.\build_exe.ps1
```

## Notes

- Default port: `50505`
- This is intended for trusted local networks.
- Messages are not encrypted.
- No internet, servers, or accounts are used.
