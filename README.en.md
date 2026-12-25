# Remote Desktop

**English** | [Bahasa Indonesia](README.md)

Control a Linux (X11) or Windows computer from the browser on your phone or another laptop.
The controlling device doesn't need to install anything.

> The app's interface and terminal messages are in Indonesian. This document shows the labels as
> they appear on screen, with their meaning.

## Features

- Live screen in the browser, with three quality levels
- Mouse and keyboard, including shortcuts such as Ctrl+Shift+T
- On phones: the screen works as a touchpad, plus mouse buttons, scrolling and zoom
- Encrypted connection (HTTPS), protected by a password

## Running

Run the server on the computer **you want to control**. Get the code first:

```bash
git clone https://github.com/fshakim/RemoteDesktop.git
cd RemoteDesktop
```

Without git, open the GitHub page, choose **Code → Download ZIP**, then extract it.

### Linux

```bash
./start.sh
```

If you see "Permission denied", run `bash start.sh`.

### Windows

1. Install Python 3.9 or newer from [python.org](https://www.python.org/downloads/).
   Keep **py launcher** checked, because `start.bat` uses it.
2. Open the project folder and double-click `start.bat`.
3. If "Windows protected your PC" appears, choose **More info → Run anyway**.
4. When Windows Firewall asks, allow **Private networks** only.
5. Make sure your Wi-Fi is set to **Private**: **Settings → Network & internet → Wi-Fi →**
   (network name) **→ Network profile type**.

Keep the black window open. Closing it stops the server.

If you missed the firewall prompt, open **Windows Security → Firewall & network protection →
Allow an app through firewall**, then tick **Private** for Python.

Options and a fixed password also work from PowerShell:

```powershell
$env:RD_PASSWORD = 'your-own-password'
.\start.bat --port 9000
```

### Once the server is running

On the first run the dependencies are downloaded automatically (internet required). The terminal
then shows:

```
Buka di browser perangkat lain:        (open in the other device's browser)
  https://192.168.x.x:8443
Password: xxxxxxxxxx
```

If that address doesn't open, check the computer's Wi-Fi IP address (`ipconfig` on Windows,
`ip -4 addr` on Linux); computers with virtual adapters have more than one.

Press `Ctrl+C` in the terminal to stop the server.

## Connecting from a phone

Connect the phone to the same Wi-Fi as the computer.

### Android (Chrome)

1. Type the address from the terminal, including `https://`.
2. When "Your connection is not private" appears, tap **Advanced → Proceed to …**.
3. Enter the password, then tap **Hubungkan** (Connect).

To open it quickly next time: **⋮ → Add to Home screen**.

### iPhone (Safari)

1. Type the address from the terminal, including `https://`.
2. When the warning appears, tap **Show Details → visit this website**.
3. Enter the password, then tap **Hubungkan** (Connect).

iPhone has not been tested. Safari sometimes refuses the connection to a self-signed certificate
even though the page loads. If that happens, use Tailscale (see below), start the server with
`--no-tls --host the-computer's-tailscale-IP`, and open `http://the-computer's-tailscale-IP:8443`.
Tailscale still encrypts the traffic. The full-screen button doesn't work on iPhone.

### Phone tips

- Turn the phone sideways to see the computer screen larger.
- Swipe to move the cursor, tap to click (see [Controls](#controls)).
- To type, open **☰ → Keyboard**.

## Connecting from a laptop or PC

On Windows, Linux or Mac, open the same address in Chrome, Edge or Firefox, get past the
certificate warning (**Advanced → Proceed**), then enter the password. The mouse and keyboard work
right away.

## Checking the certificate

To make sure you are connected to your own computer, compare the certificate's SHA-256
fingerprint in the browser with the one shown in the terminal.

## Away from home

Install [Tailscale](https://tailscale.com) on both devices, then open
`https://the-computer's-tailscale-IP:8443`. Don't expose the port to the internet with port
forwarding.

## Controls

All options are behind the **☰** icon. You can drag the icon if it covers something.

### On a phone

| Gesture | Result |
|---|---|
| Swipe with one finger | Move the cursor (like a touchpad) |
| Tap | Left click at the cursor |
| Long press | Right click at the cursor |
| **Kiri / Tengah / Kanan** buttons | Left / middle / right click at the cursor |
| Hold a mouse button + swipe | Drag |
| **Scroll** button on + swipe | Scroll at the cursor; tap the button again to turn it off |
| Pinch with two fingers | Zoom up to 5× |
| Swipe with two fingers | Pan the view while zoomed |

While zoomed, the view follows the cursor automatically.

### On a laptop or PC

Use the mouse and keyboard as usual.

### The ☰ menu

| Label | Meaning | What it does |
|---|---|---|
| Kualitas | Quality | Tajam (sharp), Sedang (medium) or Hemat data (data saver, downscaled image) |
| Keyboard | Keyboard | Opens the phone keyboard |
| Tombol mouse | Mouse buttons | Hides or shows the bottom button bar |
| Ctrl, Alt, Shift, Super | | Held down until the next key is pressed |
| Esc, Tab, Enter, Del, arrows | | Keys that phone keyboards lack |
| Reset zoom | | Back to the original size |
| Layar penuh | Full screen | In desktop Chrome/Edge, Alt+Tab and similar keys are sent too |
| Putus | Disconnect | Ends the session |

## Server options

| Option | Default | Description |
|---|---|---|
| `--port 9000` | 8443 | Use a different port |
| `--monitor 2` | 1 | Choose a monitor (0 = all) |
| `--fps 30` | 20 | Frame rate limit (1–60) |
| `--host 100.x.x.x` | 0.0.0.0 | Listen on one address only, for example Tailscale |
| `--no-tls` | off | Plain HTTP; the password and keystrokes can be intercepted |

A new password is generated every time the server starts. To use a fixed one (at least
8 characters):

```bash
RD_PASSWORD='your-own-password' ./start.sh
```

## Security

- Anyone with the password has full control of the computer. Run the server only when needed.
- After 5 wrong passwords, logins from that address are blocked for 1 minute.
- Only one controller can be active; the device that logs in last takes over.

## Troubleshooting

| Problem | Solution |
|---|---|
| The page doesn't open | Check that the address starts with `https://` and both devices are on the same Wi-Fi. Guest networks usually block device-to-device traffic. |
| Still doesn't open and the Linux firewall is on | `sudo ufw allow from 192.168.0.0/16 to any port 8443 proto tcp` |
| The interface or controls look outdated | Reload the page (menu ⋮ → ↻ in Chrome on Android). |
| Port already in use | Start with a different `--port`. |
| The picture is slow | Choose **Hemat data** quality, or lower `--fps`. |

## Limitations

- No audio, file transfer or clipboard sync yet.
- Linux Wayland sessions are not supported.
- On Windows, UAC prompts and the lock screen can't be seen or controlled. The Windows version has
  not been tested yet.
- The computer must be logged in and the server must be running.

## How it works

The server captures the screen and sends only the parts that changed, as JPEG images over a
WebSocket. The browser sends mouse movements, touches and keystrokes back, and the server applies
them to the computer.

| File | Contents |
|---|---|
| `server.py` | Server: screen capture, input control, login, certificate |
| `static/index.html` | The controller page shown in the browser |
| `requirements.txt` | Python dependencies |
| `start.sh`, `start.bat` | Set up the environment and start the server |

The Python environment and the certificate are stored outside the project folder:

| | Linux | Windows |
|---|---|---|
| Python environment | `~/.local/share/remotedesktop/venv` | `%LOCALAPPDATA%\remotedesktop\venv` |
| Certificate | `~/.config/remotedesktop` | `%APPDATA%\remotedesktop` |
