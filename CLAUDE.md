# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BlueEarKnob — Windows system tray utility for independent left/right audio channel mute/unmute control.

**Windows only** — relies on Windows Core Audio API (`IAudioEndpointVolume`).

### Tech Stack

- **GUI**: PyQt5 + qfluentwidgets (SystemTrayMenu, FluentIcon)
- **Audio API**: pycaw (Windows Core Audio `IAudioEndpointVolume`)
- **COM**: comtypes
- **Data**: JSON files in `C:\ProgramData\BlueEarKnob\`

## Architecture

```
main.pyw                    ← Entry point (tray app, no window)
core/
  audio_controller.py       ← IAudioEndpointVolume wrapper
  config.py                 ← JSON config manager (singleton)
  i18n.py                   ← Multi-language (zh_CN/zh_TW/en)
  device_manager.py         ← Audio device enumeration (mostly unused)
ui/
  settings_dialog.py        ← Settings dialog (PyQt5, no qfluentwidgets)
doc/
  mute_logic.md             ← Mute/unmute behavior specification
```

### Key Data Flow

1. `main.pyw` → `AudioController.set_default_device()` → bind to default playback device
2. User clicks mute → `_on_left_toggled()` / `_on_mute_all_toggled()` → `AudioController.set_channel_volume()` → `IAudioEndpointVolume.SetChannelVolumeLevel()`
3. State saved to `state.json` for cross-session restore
4. Operations logged to `operations.log`

### Config

- File: `C:\ProgramData\BlueEarKnob\config.json`
- Global singleton: `from core.config import config`
- Access: `config.get("key")` / `config.set("key", value)`

### i18n

- `from core.i18n import _` → `_("some text")` returns translation for current language
- `from core.i18n import tr` → `tr("text", "en")` for explicit language
- Add new strings to `_T` dict in `core/i18n.py`

### Mute Logic

**Individual ear unmute**: if the other ear has audio (>1%) → sync to it; if the other ear is also muted → fallback to saved value.

**Mute All**: sets both channels to 0 + `SetMute(True)`. Unmute All restores from saved values.

Full spec: `doc/mute_logic.md`

## Key Files

| File | Purpose |
|------|---------|
| `main.pyw` | Entry point, tray menu, mute/unmute orchestration |
| `core/audio_controller.py` | Windows API bindings for channel volume control |
| `core/config.py` | Config persistence |
| `core/i18n.py` | Translation strings and lookup |
| `ui/settings_dialog.py` | Settings window |

## Development

### Run

```bash
python main.pyw
```

### Dependencies

- PyQt5 >= 5.15
- pycaw >= 20230217
- comtypes >= 1.1.14
- PyQt-Fluent-Widgets (currently commented out in requirements, but still used at runtime)

### Data Storage

- `C:\ProgramData\BlueEarKnob\state.json` — volume restore values
- `C:\ProgramData\BlueEarKnob\config.json` — settings
- `C:\ProgramData\BlueEarKnob\operations.log` — operation log

### Important Behaviors

- App runs as system tray icon only (no window). Set `app.setQuitOnLastWindowClosed(False)`.
- All menu text uses `_()` for i18n.
- Settings dialog is pure PyQt5 (no qfluentwidgets dependency).
- `app.setQuitOnLastWindowClosed(False)` is essential for tray-only operation.
- Theme auto-follows Windows via `setTheme(Theme.AUTO)` + `qconfig`.
- Language change requires app restart (use restart button in settings).
