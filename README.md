# BlueEarKnob

**Independent left/right channel volume control for Windows audio devices.**

> [中文文档](README-zh_CN.md)

BlueEarKnob is a system tray utility that lets you mute and unmute the left and right audio channels independently. Perfect for:

- Users with unilateral hearing loss who need different volume levels per ear
- People with different ear sensitivity who want to balance audio
- Compensating for unbalanced stereo content

## Features

- **Independent ear control** — Mute/unmute left or right channel individually
- **One-click mute all** — Silence both ears instantly, restore with one click
- **Volume state persistence** — Volume levels survive app restarts; unmuting restores the exact previous levels
- **Auto-detect device** — Binds to the system default playback device on startup
- **System mute detection** — Detects and adapts to system-wide mute state
- **Operation logging** — All mute/unmute actions logged to `~/.blueearknob/operations.log`
- **Theme-aware tray icon** — Headphone icon automatically switches between dark/light variants based on Windows theme

## Requirements

- **Windows 10 / Windows 11** (uses Windows Core Audio API)
- Python 3.10+

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.pyw
```

The app runs in the system tray. Right-click the headphone icon to open the menu:

```
左耳: 已开启       ← Toggle left ear mute
右耳: 已开启       ← Toggle right ear mute
────────────────
全部静音           ← Mute/unmute both ears
────────────────
当前设备: Speaker  ← Shows active audio device (read-only)
────────────────
退出
```

> For a detailed explanation of mute/unmute behavior in all scenarios, see [Mute Logic](doc/mute_logic.md).

### How it works

On startup, BlueEarKnob automatically binds to your system's default audio render device using `IAudioEndpointVolume`. It reads the current channel volume levels and mute state, then reflects them in the tray menu.

- **Muting a channel** sets its volume to 0 and saves the previous level
- **Unmuting** restores the channel to its saved level
- **Mute All** sets both channels to 0 and enables system global mute; the previous volumes are persisted to `~/.blueearknob/state.json`
- After restart, if the system is muted, the saved levels are loaded and used for restore

### Stereo device check

Only stereo devices (2+ channels) show the mute controls. Mono devices display a warning and disable the controls.

## Data files

| File | Purpose |
|------|---------|
| `~/.blueearknob/state.json` | Saved left/right volume levels for cross-session restore |
| `~/.blueearknob/operations.log` | Timestamped log of all mute/unmute actions |

## Project structure

```
BlueEarKnob/
├── main.pyw              # App entry point (tray-only, no window)
├── core/
│   ├── audio_controller.py  # Windows IAudioEndpointVolume wrapper
│   └── device_manager.py    # Audio device enumeration (unused, set_default_device used instead)
├── doc/
│   └── mute_logic.md        # Detailed mute/unmute behavior docs
├── requirements.txt
└── README.md
```

## Technical stack

| Component | Technology |
|-----------|------------|
| GUI | PyQt5|
| Audio API | Windows Core Audio via `IAudioEndpointVolume` (pycaw) |
| COM | comtypes |
| Theme | Auto-follows Windows dark/light mode |

## Limitations

- **Windows only** — Relies entirely on Windows Core Audio API (`IAudioEndpointVolume`)
- **Per-channel control** — Effectiveness depends on audio driver/hardware support. Most modern audio devices support independent channel volume via the Windows audio engine
- **Bluetooth A2DP** — Some Bluetooth devices may not fully honor per-channel volume settings

## License

GPLv3