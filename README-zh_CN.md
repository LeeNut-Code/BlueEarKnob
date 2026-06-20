# BlueEarKnob

**Windows 音频设备左右声道独立控制工具。**

BlueEarKnob 是一个系统托盘程序，可以独立静音/取消静音左声道和右声道。适用于：

- 单侧听力受损，需要分别控制左右耳音量的用户
- 左右耳对音量敏感度不同，希望平衡音频的用户
- 音频内容左右声道不平衡，需要手动补偿的用户

## 功能

- **独立声道控制** — 左耳和右耳可分别静音/取消静音
- **一键全部静音** — 同时静音双耳，点击一次恢复
- **音量持久化** — 静音前的音量值保存到文件，重启程序后取消静音仍能精确恢复
- **自动绑定设备** — 启动后自动绑定系统默认播放设备
- **系统静音检测** — 自动检测 Windows 全局静音状态并同步到菜单
- **操作日志** — 所有静音/取消静音操作记录到 `~/.blueearknob/operations.log`
- **主题自适应** — 耳机图标随 Windows 亮/暗主题自动切换

## 运行环境

- **Windows 10 / Windows 11**（使用 Windows Core Audio API）
- Python 3.10+

## 安装

```bash
pip install -r requirements.txt
```

## 运行

```bash
python main.pyw
```

程序启动后在系统托盘运行。右键点击耳机图标打开菜单：

```
左耳: 已开启       ← 点击切换左耳静音
右耳: 已开启       ← 点击切换右耳静音
────────────────
全部静音           ← 一键静音/恢复双耳
────────────────
当前设备: Speaker  ← 显示当前音频设备（只读）
────────────────
退出
```

> 所有静音/取消静音场景的详细逻辑说明，见[静音逻辑](doc/mute_logic.md)。

### 工作原理

启动时自动绑定系统默认音频播放设备，通过 `IAudioEndpointVolume` API 读取当前声道音量和静音状态，同步到菜单显示。

- **静音某声道** — 将该声道音量设为 0，保存当前音量值
- **取消静音** — 恢复为之前保存的音量值
- **全部静音** — 双声道归零 + 系统全局静音，音量值持久化到 `~/.blueearknob/state.json`
- **重启后恢复** — 若系统处于静音状态，从文件读取上次保存的音量值用于恢复

### 立体声检测

仅立体声设备（2 声道及以上）启用声道控制功能。单声道设备会显示提示并禁用控制。

## 数据文件

| 文件 | 用途 |
|------|------|
| `~/.blueearknob/state.json` | 保存左右声道音量值，用于跨会话恢复 |
| `~/.blueearknob/operations.log` | 带时间戳的操作日志 |

## 项目结构

```
BlueEarKnob/
├── main.pyw              # 入口（纯托盘模式，无窗口）
├── core/
│   ├── audio_controller.py  # Windows IAudioEndpointVolume 封装
│   └── device_manager.py    # 音频设备管理（当前未启用）
├── doc/
│   └── mute_logic.md        # 静音逻辑文档
├── requirements.txt
├── README.md
└── README.zh.md
```

## 技术栈

| 组件 | 技术 |
|------|------|
| GUI | PyQt5|
| 音频 API | Windows Core Audio 通过 `IAudioEndpointVolume`（pycaw） |
| COM 交互 | comtypes |
| 主题 | 自动跟随 Windows 亮/暗模式 |

## 已知限制

- **仅支持 Windows** — 完全依赖 Windows Core Audio API
- **声道控制效果** — 取决于音频驱动/硬件支持。多数现代音频设备通过 Windows 音频引擎支持独立声道控制
- **蓝牙 A2DP** — 部分蓝牙设备可能不完全支持独立声道音量设置

## 许可

GPLv3