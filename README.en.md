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
- The phone can serve as an extra monitor
- Android phones can connect over a USB cable, without Wi-Fi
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
3. Enter the password, then tap **Remote Desktop** or **Jadikan monitor tambahan** (extra monitor).

To open it quickly next time: **⋮ → Add to Home screen**.

### iPhone (Safari)

1. Type the address from the terminal, including `https://`.
2. When the warning appears, tap **Show Details → visit this website**.
3. Enter the password, then tap **Remote Desktop** or **Jadikan monitor tambahan** (extra monitor).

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

## Phone as an extra monitor

On the login page, choose **Jadikan monitor tambahan** (use as an extra monitor). The computer's
desktop is extended and the phone shows the new area. Drag windows there with the computer's mouse,
as with any monitor.

- **Letak monitor tambahan** (extra monitor position) sets where the phone sits: Kanan (right),
  Kiri (left), Atas (above) or Bawah (below).
- The resolution is 720 lines, landscape, matching the phone's screen shape. Turn the phone
  sideways.
- The phone behaves like a touchscreen: tap = click that spot, long press = right click,
  swipe = scroll, pinch = zoom. The **☰** menu is still available.
- Choose **☰ → Putus** (Disconnect) when done. The extra monitor disappears and its windows return
  to the main screen. The same happens if the connection drops or the server stops.
- You can move or resize the extra monitor in the Display settings; the picture on the phone
  follows.
- If you use the **Plank** dock, its position is fixed automatically after the layout changes.

**Linux (X11):** uses a free display port (for example HDMI) through `xrandr`. It needs the
`xrandr` and `cvt` programs (included in Linux Mint). Not every graphics card allows this; it has
been tested on AMD Radeon (`amdgpu` driver).

### Wallpaper and full screen (one-time setup)

```bash
sudo bash setup-monitor.sh
```

Without it the phone still shows the extra area, but the desktop (for example Cinnamon) doesn't
treat it as a monitor: the background is black and apps can't maximize or go full screen there.

When the phone connects, the monitor takes a few seconds to appear.

The script installs a small root-owned command that can only mark an external display port as
"connected" or restore it, plus a `sudo` rule letting your account run that one command without a
password. Uninstall with `sudo bash setup-monitor.sh --remove`.

If the server is force-killed and the extra monitor stays behind, start the server again (the
leftover is removed automatically) or log out.

**Windows:** Windows can't create a display without a driver. This mode only shows a second monitor
that already exists, either a physical one or a
[virtual display driver](https://github.com/VirtualDrivers/Virtual-Display-Driver). Not tested.

## Over a USB cable

For Android phones. Data travels over the cable, so no Wi-Fi is needed and it is usually much
smoother, especially as an extra monitor.

1. **On the phone, once:** enable **Developer options** (**Settings → About phone**, tap
   **Build number** 7 times), then turn on **USB debugging**.
2. Start the server with `./start.sh --usb` (Windows: `start.bat --usb`).
3. Plug in the phone and tap **Allow** on the USB debugging prompt.
4. In Chrome on the phone, open `https://localhost:8443`, get past the certificate warning, then
   log in.

This needs the `adb` program: it comes with Android Studio, or use `sudo apt install adb` on Linux,
or [SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools) on Windows.
Add `--host 127.0.0.1` if the server should be reachable over the cable only.

USB debugging gives the computer broad access to the phone. Turn it off when not in use, and don't
choose "Always allow" on a computer that isn't yours. iPhone is not supported.

## Controls

All options are behind the **☰** icon. You can drag the icon if it covers something.

### On a phone (Remote Desktop mode)

Controls in extra monitor mode are described in [that section](#phone-as-an-extra-monitor).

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
| Layar penuh | Full screen | Fills the screen; in desktop Chrome/Edge, Alt+Tab and similar keys are sent too |
| Putus | Disconnect | Ends the session |

## Server options

| Option | Default | Description |
|---|---|---|
| `--port 9000` | 8443 | Use a different port |
| `--monitor 2` | 1 | Choose a monitor (0 = all) |
| `--fps 20` | 30 | Frame rate limit (1–60) |
| `--virtual-height 600` | 720 | Height of the extra monitor; smaller means larger text on the phone |
| `--host 100.x.x.x` | 0.0.0.0 | Listen on one address only, for example Tailscale |
| `--usb` | off | USB cable connection for Android phones (see above) |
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
| The picture is slow or stutters | Choose **Hemat data** quality, use 5 GHz Wi-Fi, or connect with **USB tethering** and open the computer's USB IP address. On the same network, the LAN address is lighter than Tailscale. On a Linux laptop, turn off Wi-Fi power saving: `sudo iwconfig wlp2s0 power off`. |
| Full screen doesn't work | Open the page in Google Chrome. |
| "Monitor tambahan dimatikan di komputer" (the extra monitor was turned off on the computer) | It was turned off from the Display settings or by another program. Log in again from the phone. |
| The extra monitor is black, or apps can't go full screen there | Run `sudo bash setup-monitor.sh` once, then restart the server. |
| The phone isn't detected over the cable | Check that the server was started with `--usb`, USB debugging is on, and the cable carries data (not charge-only). Check with `adb devices`. |
| The laptop's internet uses the phone's data plan | That is caused by **USB tethering**. Use `--usb` instead, which doesn't change the network. |

## Limitations

- No audio, file transfer or clipboard sync yet.
- Linux Wayland sessions are not supported.
- On Windows, UAC prompts and the lock screen can't be seen or controlled. The Windows version has
  not been tested yet.
- The computer must be logged in and the server must be running.

## How it works

The server captures the screen and sends only the parts that changed, as JPEG images over a
WebSocket. The browser sends mouse movements, touches and keystrokes back, and the server applies
them to the computer. When a large area changes, images are sent at lower quality to keep motion
smooth, then sharpened once the screen is still.

| File | Contents |
|---|---|
| `server.py` | Server: screen capture, input control, login, certificate |
| `virtual_monitor.py` | Creates and removes the extra monitor |
| `setup-monitor.sh` | One-time setup so the desktop recognizes the extra monitor |
| `usb_cable.py` | USB cable connection (`adb reverse`) |
| `static/index.html` | The controller page shown in the browser |
| `requirements.txt` | Python dependencies |
| `start.sh`, `start.bat` | Set up the environment and start the server |

The Python environment and the certificate are stored outside the project folder:

| | Linux | Windows |
|---|---|---|
| Python environment | `~/.local/share/remotedesktop/venv` | `%LOCALAPPDATA%\remotedesktop\venv` |
| Certificate | `~/.config/remotedesktop` | `%APPDATA%\remotedesktop` |
