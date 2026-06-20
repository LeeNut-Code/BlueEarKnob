# Mute/Unmute Logic

## 1. Individual Channel Mute

### Mute Left
```
Save left ear current volume → _left_prev_vol
Set left channel to 0
```

### Unmute Left
```
if right ear has audio (> 1%)   → set left to right ear volume (sync)
if right ear also muted (≈ 0%)  → set left to _left_prev_vol (fallback to own saved value)
if system global mute on         → unmute system first
```

### Mute Right
```
Save right ear current volume → _right_prev_vol
Set right channel to 0
```

### Unmute Right
```
if left ear has audio (> 1%)   → set right to left ear volume (sync)
if left ear also muted (≈ 0%)  → set right to _right_prev_vol (fallback)
if system global mute on        → unmute system first
```

---

## 2. Mute All / Unmute All

### Mute All
```
Save left ear volume → _left_prev_vol
Save right ear volume → _right_prev_vol
Set left channel to 0
Set right channel to 0
Set system global mute → SetMute(True)
```

### Unmute All
```
Set left channel to _left_prev_vol (own saved value)
Set right channel to _right_prev_vol (own saved value)
Unset system global mute → SetMute(False)
```

> Note: Unmute All does **not** sync channels. Each ear restores from its own saved value.

---

## 3. Startup Detection

### System globally muted
```
Read state.json → left restore value, right restore value
Mark both ears as muted
Wait for user to click "Unmute All" → restore from file values
```

### System not muted, but some channel at 0
```
Left=0, right has audio  → _left_prev_vol takes right value (prepare sync)
Right=0, left has audio  → _right_prev_vol takes left value
Both at 0                → default 50%
```

---

## 4. Scenario Examples

| Action | Left Ear | Right Ear |
|--------|----------|-----------|
| Initial | 60% | 60% |
| Mute Left | **0%** | 60% |
| Mute Right | 0% | **0%** |
| Unmute Left → right also muted, fallback to `_left_prev_vol=60%` | **60%** | 0% |
| Unmute Right → left has audio(60%), sync | 60% | **60%** |
| Mute All | **0%** | **0%** |
| Unmute All → each channel uses its own saved value | **60%** | **60%** |

---

## 5. State Persistence

| File | Location | Purpose |
|------|----------|---------|
| `state.json` | `~/.blueearknob/` | Saves `left_prev_vol` / `right_prev_vol` on every mute action, loaded on startup if system is muted |
| `operations.log` | `~/.blueearknob/` | Timestamped log of all mute/unmute actions |
