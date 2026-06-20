"""
BlueEarKnob — 蓝牙耳机左右耳音量独立控制（托盘模式）

纯系统托盘运行，自动绑定默认音频设备，通过右键菜单控制：
  - 左耳: 已开启 / 已静音  (左声道独立静音)
  - 右耳: 已开启 / 已静音  (右声道独立静音)
  - ───────────
  - 全部静音 / 取消全部静音  (一键控制)
  - ───────────
  - 当前设备: xxx          (仅显示，不可点击)
  - ───────────
  - 退出
"""

import json
import logging
import os
import sys
import winreg
from datetime import datetime

import comtypes
import ctypes
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtWidgets import QAction, QApplication, QDialog, QLabel, QMessageBox, QPushButton, QSystemTrayIcon, QVBoxLayout
from qfluentwidgets import FluentIcon, setTheme, Theme, SystemTrayMenu
from qfluentwidgets.common.config import qconfig

from core.audio_controller import AudioController
from core.config import config
from core.i18n import _
from ui.settings_dialog import SettingsDialog
from pycaw.pycaw import AudioUtilities

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("BlueEarKnob")


# ══════════════════════════════════════════════════════════════════
# COM
# ══════════════════════════════════════════════════════════════════


def init_com() -> bool:
    try:
        comtypes.CoInitializeEx(comtypes.COINIT_APARTMENTTHREADED)
        logger.info("COM 初始化成功")
        return True
    except Exception as e:
        logger.critical("COM 初始化失败: %s", e)
        return False


def uninit_com():
    try:
        comtypes.CoUninitialize()
        logger.info("COM 已释放")
    except Exception:
        pass


# ══════════════════════════════════════════════════════════════════
# 托盘应用
# ══════════════════════════════════════════════════════════════════


class BlueEarKnobTray:
    """纯系统托盘应用"""

    # 数据目录从 config 读取
    _STATE_FILE = config.state_file
    _LOG_FILE = config.log_file

    def __init__(self):
        self._ac = AudioController()

        # 静音状态追踪
        self._both_muted = False
        self._left_muted = False
        self._right_muted = False
        self._left_prev_vol = 1.0
        self._right_prev_vol = 1.0
        self._device_connected = False
        self._is_stereo = False
        self._current_device_name = None

        self._setup_tray()
        self._setup_menu()
        self._bind_default_device()
        self._start_polling()

    # ── 托盘 ────────────────────────────────────────────────────

    def _setup_tray(self):
        app = QApplication.instance()
        self._tray = QSystemTrayIcon(app)
        self._set_tray_icon()
        self._tray.setToolTip(f"BlueEarKnob — {_("音频声道控制器")}")

        qconfig.themeChangedFinished.connect(self._on_theme_changed)
        self._tray.show()

    def _set_tray_icon(self):
        self._tray.setIcon(FluentIcon.HEADPHONE.qicon())

    def _on_theme_changed(self):
        self._set_tray_icon()

    # ── 持久化 ────────────────────────────────────────────────────

    def _ensure_data_dir(self):
        os.makedirs(config.data_dir, exist_ok=True)

    def _save_state(self):
        """保存当前音量恢复值到文件，重启后可以恢复"""
        self._ensure_data_dir()
        try:
            state = {
                "left_prev_vol": round(self._left_prev_vol, 4),
                "right_prev_vol": round(self._right_prev_vol, 4),
            }
            with open(self._STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(state, f)
            logger.info("状态已保存: L=%s R=%s", state["left_prev_vol"], state["right_prev_vol"])
        except Exception as e:
            logger.warning("保存状态失败: %s", e)

    def _load_state(self) -> dict:
        """读取上次保存的音量恢复值"""
        try:
            if os.path.isfile(self._STATE_FILE):
                with open(self._STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                logger.info("状态已加载: L=%s R=%s", data.get("left_prev_vol"), data.get("right_prev_vol"))
                return data
        except Exception as e:
            logger.warning("读取状态失败: %s", e)
        return {}

    def _log_op(self, action: str, detail: str = ""):
        """记录操作日志"""
        if not config.get("log_enabled"):
            return
        self._ensure_data_dir()
        try:
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            line = f"[{ts}] {action}"
            if detail:
                line += f" — {detail}"
            with open(self._LOG_FILE, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception as e:
            logger.warning("写入日志失败: %s", e)

    # ── 菜单 ────────────────────────────────────────────────────

    def _setup_menu(self):
        self._menu = SystemTrayMenu()

        # ── 左耳 ──
        self._left_action = QAction(_("左耳: 已开启"))
        self._left_action.setCheckable(True)
        self._left_action.setChecked(True)
        self._left_action.setEnabled(False)
        self._left_action.triggered.connect(self._on_left_toggled)

        # ── 右耳 ──
        self._right_action = QAction(_("右耳: 已开启"))
        self._right_action.setCheckable(True)
        self._right_action.setChecked(True)
        self._right_action.setEnabled(False)
        self._right_action.triggered.connect(self._on_right_toggled)

        self._menu.addAction(self._left_action)
        self._menu.addAction(self._right_action)
        self._menu.addSeparator()

        # ── 全部静音 ──
        self._mute_all_action = QAction(_("全部静音"))
        self._mute_all_action.setEnabled(False)
        self._mute_all_action.triggered.connect(self._on_mute_all_toggled)
        self._menu.addAction(self._mute_all_action)

        self._menu.addSeparator()

        # ── 当前设备（只读显示）──
        self._device_info = QAction(_("当前设备: 加载中..."))
        self._device_info.setEnabled(False)
        self._menu.addAction(self._device_info)

        self._menu.addSeparator()

        # ── 设备属性 ──
        dev_prop_action = QAction(_("设备属性"))
        dev_prop_action.triggered.connect(self._open_device_properties)
        self._menu.addAction(dev_prop_action)

        # ── 设置 ──
        settings_action = QAction((_("设置")))
        settings_action.triggered.connect(self._open_settings)
        self._menu.addAction(settings_action)

        self._menu.addSeparator()

        # ── 退出 ──
        exit_action = QAction((_("退出")))
        exit_action.triggered.connect(self._quit)
        self._menu.addAction(exit_action)

        self._tray.setContextMenu(self._menu)

    # ── 绑定默认设备 ─────────────────────────────────────────────

    def _bind_default_device(self):
        """自动绑定系统默认音频播放设备"""
        try:
            ok, name, channel_count = self._ac.set_default_device()
        except Exception:
            ok = False
            name = None
            channel_count = 0

        if not ok:
            self._device_connected = False
            self._device_info.setText(_("当前设备: 无可用设备"))
            self._tray.setToolTip("BlueEarKnob — 无可用设备")
            self._update_mute_controls()
            return

        self._device_connected = True
        self._is_stereo = channel_count >= 2
        self._current_device_name = name

        # 设备切换时按设置重置静音状态
        if config.get("reset_mute_on_switch"):
            self._left_muted = False
            self._right_muted = False
            self._both_muted = False

        # 更新设备名称显示
        short_name = name[:40] + "..." if name and len(name) > 40 else (name or "未知设备")
        self._device_info.setText(f'{_("当前设备:")} {short_name}')
        self._tray.setToolTip(f"BlueEarKnob — {name}")

        if not self._is_stereo:
            logger.info("设备 %s 为单声道，禁用声道控制", name)
            self._device_info.setText(f'{_("当前设备:")} {short_name}')
            self._update_mute_controls()
            return

        # 读取当前音量，检测静音状态（包括系统全局静音）
        vols = self._ac.get_current_volumes()
        system_muted = self._ac.get_mute()

        if vols:
            ch0 = vols[0] if len(vols) >= 1 else 0.5
            ch1 = vols[1] if len(vols) >= 2 else 0.5

            # 全局静音时，声道音量值不归零，但用户实际听不到声音
            # 此时标记双耳为已静音，优先从上次保存的状态恢复音量值
            if system_muted:
                saved = self._load_state()
                if saved:
                    self._left_prev_vol = saved.get("left_prev_vol", max(ch0, 0.5))
                    self._right_prev_vol = saved.get("right_prev_vol", max(ch1, 0.5))
                else:
                    self._left_prev_vol = max(ch0, 0.5)
                    self._right_prev_vol = max(ch1, 0.5)
                self._left_muted = True
                self._right_muted = True
            else:
                # 某个声道静音时，用另一声道音量作为恢复值
                self._left_prev_vol = ch1 if ch0 < 0.01 else ch0
                self._right_prev_vol = ch0 if ch1 < 0.01 else ch1
                # 双耳都静音时默认 50%
                if self._left_prev_vol < 0.01 and self._right_prev_vol < 0.01:
                    self._left_prev_vol = self._right_prev_vol = config.get("default_restore_vol", 50) / 100

                self._left_muted = ch0 < 0.01
                self._right_muted = ch1 < 0.01

            self._both_muted = self._left_muted and self._right_muted

        self._left_action.setChecked(not self._left_muted)
        self._right_action.setChecked(not self._right_muted)
        self._left_action.setText(_("左耳: 已静音") if self._left_muted else _("左耳: 已开启"))
        self._right_action.setText(_("右耳: 已静音") if self._right_muted else _("右耳: 已开启"))
        self._mute_all_action.setText(_("取消全部静音") if self._both_muted else _("全部静音"))

        self._update_mute_controls()
        logger.info("自动绑定默认设备: %s（声道: %d）", name, channel_count)

    # ── 左右耳独立静音 ─────────────────────────────────────────

    def _on_left_toggled(self, enabled: bool):
        if not self._device_connected or not self._is_stereo:
            self._left_action.setChecked(not enabled)
            return

        if enabled:
            vols = self._ac.get_current_volumes()
            other_vol = vols[1] if len(vols) >= 2 else 0.5
            # 另一耳也有声音 → 同步；另一耳也静音了 → 用自己的保存值
            # 按设置选择同步策略
            if config.get("unmute_sync_mode") == "sync":
                sync_vol = other_vol if other_vol > 0.01 else config.get("backup_restore_vol", 30) / 100
            else:
                sync_vol = self._left_prev_vol
            self._ac.set_channel_volume(0, sync_vol)
            if self._ac.get_mute():
                self._ac.set_mute(False)
            self._left_action.setText(_("左耳: 已开启"))
            self._log_op("左耳取消静音", f"音量 {int(sync_vol * 100)}%")
            logger.info("左耳已开启（音量: %d%%）", int(sync_vol * 100))
        else:
            vols = self._ac.get_current_volumes()
            if len(vols) >= 1:
                self._left_prev_vol = vols[0]
            self._ac.set_channel_volume(0, 0.0)
            self._left_action.setText(_("左耳: 已静音"))
            self._log_op("左耳静音")
            logger.info("左耳已静音")
        self._left_muted = not enabled
        self._save_state()
        self._update_mute_all_state()

    def _on_right_toggled(self, enabled: bool):
        if not self._device_connected or not self._is_stereo:
            self._right_action.setChecked(not enabled)
            return

        if enabled:
            vols = self._ac.get_current_volumes()
            other_vol = vols[0] if len(vols) >= 1 else 0.5
            # 另一耳也有声音 → 同步；另一耳也静音了 → 用自己的保存值
            if config.get("unmute_sync_mode") == "sync":
                sync_vol = other_vol if other_vol > 0.01 else config.get("backup_restore_vol", 30) / 100
            else:
                sync_vol = self._right_prev_vol
            self._ac.set_channel_volume(1, sync_vol)
            if config.get("unmute_release_system") and self._ac.get_mute():
                self._ac.set_mute(False)
            self._right_action.setText(_("右耳: 已开启"))
            self._log_op("右耳取消静音", f"音量 {int(sync_vol * 100)}%")
            logger.info("右耳已开启（音量: %d%%）", int(sync_vol * 100))
        else:
            vols = self._ac.get_current_volumes()
            if len(vols) >= 2:
                self._right_prev_vol = vols[1]
            self._ac.set_channel_volume(1, 0.0)
            self._right_action.setText(_("右耳: 已静音"))
            self._log_op("右耳静音")
            logger.info("右耳已静音")
        self._right_muted = not enabled
        self._save_state()
        self._update_mute_all_state()

    # ── 全部静音/取消静音 ──────────────────────────────────────

    def _on_mute_all_toggled(self):
        if not self._device_connected or not self._is_stereo:
            return

        if self._both_muted:
            # 先恢复各声道音量（在静音状态下设好），再解除全局静音
            self._ac.set_channel_volume(0, self._left_prev_vol)
            self._ac.set_channel_volume(1, self._right_prev_vol)
            if config.get("unmute_release_system") and self._ac.get_mute():
                self._ac.set_mute(False)
            self._left_muted = False
            self._right_muted = False
            self._both_muted = False
            self._left_action.setChecked(True)
            self._right_action.setChecked(True)
            self._left_action.setText(_("左耳: 已开启"))
            self._right_action.setText(_("右耳: 已开启"))
            self._mute_all_action.setText(_("全部静音"))
            self._log_op("全部取消静音", f"左 {int(self._left_prev_vol * 100)}% 右 {int(self._right_prev_vol * 100)}%")
            logger.info("全部取消静音")
        else:
            # 保存当前音量
            vols = self._ac.get_current_volumes()
            if len(vols) >= 1:
                self._left_prev_vol = vols[0] or self._left_prev_vol
            if len(vols) >= 2:
                self._right_prev_vol = vols[1] or self._right_prev_vol

            # 静音全部（设置全局静音标志 + 声道归零）
            self._ac.set_channel_volume(0, 0.0)
            self._ac.set_channel_volume(1, 0.0)
            self._ac.set_mute(True)
            self._left_muted = True
            self._right_muted = True
            self._both_muted = True
            self._left_action.setChecked(False)
            self._right_action.setChecked(False)
            self._left_action.setText(_("左耳: 已静音"))
            self._right_action.setText(_("右耳: 已静音"))
            self._mute_all_action.setText(_("取消全部静音"))
            self._log_op(_("全部静音"), f"已保存 左 {int(self._left_prev_vol * 100)}% 右 {int(self._right_prev_vol * 100)}%")
            logger.info(_("全部静音"))
        self._save_state()

    # ── 控件状态更新 ───────────────────────────────────────────

    def _update_mute_controls(self):
        can_control = self._device_connected and self._is_stereo
        self._left_action.setEnabled(can_control)
        self._right_action.setEnabled(can_control)
        self._mute_all_action.setEnabled(can_control)

    def _update_mute_all_state(self):
        if self._left_muted and self._right_muted:
            self._both_muted = True
            self._mute_all_action.setText(_("取消全部静音"))
        else:
            self._both_muted = False
            self._mute_all_action.setText(_("全部静音"))

    # ── 轮询 ────────────────────────────────────────────────────

    def _start_polling(self):
        self._poll_timer = QTimer()
        self._poll_timer.timeout.connect(self._poll_device)
        self._poll_timer.start(2000)

    def _poll_device(self):
        """定期检测设备连接状态和默认设备切换"""
        # 检测默认播放设备是否切换
        try:
            speakers = AudioUtilities.GetSpeakers()
            cur = speakers.FriendlyName
            if self._device_connected and cur != self._current_device_name:
                logger.info("默认设备已切换: %s -> %s", self._current_device_name, cur)
                self._bind_default_device()
                return
        except Exception:
            pass

        if not self._device_connected:
            self._bind_default_device()
            return

        vols = self._ac.get_current_volumes()
        if not vols:
            logger.warning("设备已断开")
            self._device_connected = False
            self._device_info.setText(_("当前设备: 已断开"))
            self._tray.setToolTip("BlueEarKnob — 设备已断开")
            self._update_mute_controls()

    # ── 设备属性 / 设置 ──────────────────────────────────────────

    def _open_device_properties(self):
        """打开 Windows 声音设置页面"""
        try:
            os.startfile("ms-settings:sound")
            self._log_op("打开设备属性")
        except Exception as e:
            logger.warning("打开声音设置失败: %s", e)

    def _open_settings(self):
        """打开程序设置窗口"""
        dlg = SettingsDialog()
        dlg.exec_()

    def _quit(self):
        self._poll_timer.stop()
        self._tray.hide()
        QApplication.instance().quit()


# ══════════════════════════════════════════════════════════════════
# 主入口
# ══════════════════════════════════════════════════════════════════


def main():
    if not init_com():
        app = QApplication(sys.argv)
        QMessageBox.critical(None, "初始化失败", "无法初始化 Windows 音频系统。")
        sys.exit(1)

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("BlueEarKnob")
    app.setQuitOnLastWindowClosed(False)

    # 设置 AppUserModelID 确保 Windows 通知可正常弹出
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("BlueEarKnob")
    except Exception:
        pass

    setTheme(Theme.AUTO)

    _ = BlueEarKnobTray()

    exit_code = app.exec()
    uninit_com()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()