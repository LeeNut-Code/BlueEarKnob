"""
core/i18n.py — 多语言支持（简体中文 / 繁体中文 / English）
"""

# ── 语言列表 ────────────────────────────────────────────────

LANGUAGES = {
    "zh_CN": "简体中文",
    "zh_TW": "繁體中文",
    "en":    "English",
}

# ── 翻译表 ──────────────────────────────────────────────────

_T = {
    # 主菜单
    "左耳: 已开启":           {"zh_CN": "左耳: 已开启",  "zh_TW": "左耳: 已開啟",  "en": "Left: On"},
    "左耳: 已静音":           {"zh_CN": "左耳: 已静音",  "zh_TW": "左耳: 已靜音",  "en": "Left: Muted"},
    "右耳: 已开启":           {"zh_CN": "右耳: 已开启",  "zh_TW": "右耳: 已開啟",  "en": "Right: On"},
    "右耳: 已静音":           {"zh_CN": "右耳: 已静音",  "zh_TW": "右耳: 已靜音",  "en": "Right: Muted"},
    "全部静音":               {"zh_CN": "全部静音",     "zh_TW": "全部靜音",     "en": "Mute All"},
    "取消全部静音":           {"zh_CN": "取消全部静音", "zh_TW": "取消全部靜音", "en": "Unmute All"},
    "设备属性":               {"zh_CN": "设备属性",     "zh_TW": "設備屬性",     "en": "Device Properties"},
    "设置":                   {"zh_CN": "设置",         "zh_TW": "設定",         "en": "Settings"},
    "退出":                   {"zh_CN": "退出",         "zh_TW": "退出",         "en": "Exit"},

    # 状态栏
    "音频声道控制器":         {"zh_CN": "音频声道控制器", "zh_TW": "音頻聲道控制器", "en": "Audio Channel Controller"},
    "当前设备: 加载中...":    {"zh_CN": "当前设备: 加载中...", "zh_TW": "當前設備: 載入中...", "en": "Current device: Loading..."},
    "当前设备: 无可用设备":   {"zh_CN": "当前设备: 无可用设备", "zh_TW": "當前設備: 無可用設備", "en": "Current device: No device"},
    "当前设备: 已断开":       {"zh_CN": "当前设备: 已断开", "zh_TW": "當前設備: 已斷開", "en": "Current device: Disconnected"},

    # 设置对话框
    "BlueEarKnob 设置":      {"zh_CN": "BlueEarKnob 设置", "zh_TW": "BlueEarKnob 設定", "en": "BlueEarKnob Settings"},
    "设备":                   {"zh_CN": "设备",           "zh_TW": "設備",           "en": "Device"},
    "切换设备时自动取消全部静音": {"zh_CN": "切换设备时自动取消全部静音", "zh_TW": "切換設備時自動取消全部靜音", "en": "Reset mute on device switch"},
    "声道控制":               {"zh_CN": "声道控制",       "zh_TW": "聲道控制",       "en": "Channel Control"},
    "取消静音恢复方式:":      {"zh_CN": "取消静音恢复方式:", "zh_TW": "取消靜音恢復方式:", "en": "Unmute mode:"},
    "同步到另一耳":           {"zh_CN": "同步到另一耳",   "zh_TW": "同步到另一耳",   "en": "Sync to other ear"},
    "恢复自身保存值":         {"zh_CN": "恢复自身保存值", "zh_TW": "恢復自身保存值", "en": "Restore own value"},
    "恢复音量:":              {"zh_CN": "恢复音量:",       "zh_TW": "恢復音量:",       "en": "Restore volume:"},
    "默认恢复值":             {"zh_CN": "默认恢复值",     "zh_TW": "默認恢復值",     "en": "Default restore"},
    "备用恢复值":             {"zh_CN": "备用恢复值",     "zh_TW": "備用恢復值",     "en": "Backup restore"},
    "取消静音时解除系统全局静音": {"zh_CN": "取消静音时解除系统全局静音", "zh_TW": "取消靜音時解除系統全域靜音", "en": "Unmute system on restore"},
    "日志":                   {"zh_CN": "日志",           "zh_TW": "日誌",           "en": "Logging"},
    "启用操作日志":           {"zh_CN": "启用操作日志",   "zh_TW": "啟用操作日誌",   "en": "Enable logging"},
    "日志保留天数:":          {"zh_CN": "日志保留天数:",   "zh_TW": "日誌保留天數:",   "en": "Retention:"},
    "打开日志":               {"zh_CN": "打开日志",       "zh_TW": "開啟日誌",       "en": "Open Log"},
    "数据目录":               {"zh_CN": "数据目录",       "zh_TW": "數據目錄",       "en": "Data Folder"},
    "语言":                   {"zh_CN": "语言",           "zh_TW": "語言",           "en": "Language"},
    "关于":                   {"zh_CN": "关于",           "zh_TW": "關於",           "en": "About"},
    "版本:":                  {"zh_CN": "版本:",          "zh_TW": "版本:",          "en": "Version:"},
    "项目:":                  {"zh_CN": "项目:",          "zh_TW": "項目:",          "en": "Project:"},
    "关闭":                   {"zh_CN": "关闭",           "zh_TW": "關閉",           "en": "Close"},

    # 日志保留选项
    "7 天":  {"zh_CN": "7 天",  "zh_TW": "7 天",  "en": "7 days"},
    "30 天": {"zh_CN": "30 天", "zh_TW": "30 天", "en": "30 days"},
    "90 天": {"zh_CN": "90 天", "zh_TW": "90 天", "en": "90 days"},
    "永久":  {"zh_CN": "永久",   "zh_TW": "永久",   "en": "Forever"},

    # 语言选项
    "简体中文": {"zh_CN": "简体中文", "zh_TW": "簡體中文", "en": "简体中文"},
    "繁體中文": {"zh_CN": "繁體中文", "zh_TW": "繁體中文", "en": "繁體中文"},
    "English":  {"zh_CN": "English",  "zh_TW": "English",  "en": "English"},
}

# ── 翻译函数 ────────────────────────────────────────────────


def tr(text: str, lang: str = None) -> str:
    """返回 text 在当前语言下的翻译，找不到原文则返回 text"""
    from core.config import config
    if lang is None:
        lang = config.get("language")
    return _T.get(text, {}).get(lang, text)


def _(text: str) -> str:
    """简化调用：_(text) 等价于 tr(text)"""
    return tr(text)


def on_language_changed():
    """语言切换后刷新全局 i18n 缓存（预留）"""
    pass
