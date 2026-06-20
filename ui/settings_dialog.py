"""
ui/settings_dialog.py — BlueEarKnob 设置窗口

纯 PyQt5 实现，QGroupBox 分组，部分设置水平并列排列。
支持动态切换语言。
"""

import logging
import os
import subprocess
import sys
import winreg

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
)

from core.config import config
from core.i18n import _, tr

logger = logging.getLogger(__name__)

_APP_VERSION = "1.0.0"


def _open_file(path: str):
    try:
        os.startfile(path)
    except Exception as e:
        logger.warning("打开文件失败: %s", e)


def _open_folder(path: str):
    try:
        subprocess.Popen(["explorer", path])
    except Exception as e:
        logger.warning("打开目录失败: %s", e)


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._controls = {}  # 保存控件引用，retranslate 时用
        self.setWindowTitle(_("BlueEarKnob 设置"))
        self.setWindowIcon(self._make_gear_icon())
        self.resize(500, 520)
        self.setMinimumWidth(420)
        self._setup_ui()

    @staticmethod
    def _make_gear_icon():
        """绘制齿轮图标，适配系统亮/暗主题"""
        from PyQt5.QtGui import QPixmap, QPainter, QFont, QColor
        from qfluentwidgets import isDarkTheme
        pm = QPixmap(48, 48)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(p.Antialiasing)
        p.setFont(QFont('Segoe UI Symbol', 30))
        color = QColor(200, 200, 200) if isDarkTheme() else QColor(60, 60, 60)
        p.setPen(color)
        p.drawText(pm.rect(), Qt.AlignCenter, chr(9881))
        p.end()
        return QIcon(pm)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # ═══════ 设备 ═══════
        self._g1 = QGroupBox(_("设备"))
        h1 = QHBoxLayout(self._g1)
        self._reset_mute_cb = QCheckBox(_("切换设备时自动取消全部静音"))
        self._reset_mute_cb.setChecked(config.get("reset_mute_on_switch"))
        self._reset_mute_cb.toggled.connect(
            lambda v: config.set("reset_mute_on_switch", v))
        h1.addWidget(self._reset_mute_cb)
        h1.addStretch()
        layout.addWidget(self._g1)

        # ═══════ 声道控制 ═══════
        self._g2 = QGroupBox(_("声道控制"))
        f2 = QFormLayout(self._g2)
        f2.setSpacing(6)

        self._sync_combo = QComboBox()
        self._sync_combo.addItems([_("同步到另一耳"), _("恢复自身保存值")])
        self._sync_combo.setCurrentIndex(
            0 if config.get("unmute_sync_mode") == "sync" else 1)
        self._sync_combo.currentIndexChanged.connect(self._on_sync_mode)
        self._sync_label = _("取消静音恢复方式:")
        f2.addRow(self._sync_label, self._sync_combo)

        h_sliders = QHBoxLayout()
        h_sliders.setSpacing(16)

        v1 = QVBoxLayout()
        v1.setSpacing(2)
        self._def_vol_title = QLabel(_("默认恢复值"))
        v1.addWidget(self._def_vol_title)
        self._def_vol_slider = QSlider(Qt.Horizontal)
        self._def_vol_slider.setRange(0, 100)
        self._def_vol_slider.setValue(config.get("default_restore_vol"))
        self._def_vol_label = QLabel(f"{config.get('default_restore_vol')}%")
        self._def_vol_label.setFixedWidth(28)
        self._def_vol_slider.valueChanged.connect(self._on_def_vol)
        s1 = QHBoxLayout()
        s1.addWidget(self._def_vol_slider, 1)
        s1.addWidget(self._def_vol_label)
        v1.addLayout(s1)
        h_sliders.addLayout(v1)

        v2 = QVBoxLayout()
        v2.setSpacing(2)
        self._backup_vol_title = QLabel(_("备用恢复值"))
        v2.addWidget(self._backup_vol_title)
        self._backup_vol_slider = QSlider(Qt.Horizontal)
        self._backup_vol_slider.setRange(0, 100)
        self._backup_vol_slider.setValue(config.get("backup_restore_vol"))
        self._backup_vol_label = QLabel(f"{config.get('backup_restore_vol')}%")
        self._backup_vol_label.setFixedWidth(28)
        self._backup_vol_slider.valueChanged.connect(self._on_backup_vol)
        s2 = QHBoxLayout()
        s2.addWidget(self._backup_vol_slider, 1)
        s2.addWidget(self._backup_vol_label)
        v2.addLayout(s2)
        h_sliders.addLayout(v2)

        self._vol_sliders_label = _("恢复音量:")
        f2.addRow(self._vol_sliders_label, h_sliders)

        self._unmute_release_cb = QCheckBox(_("取消静音时解除系统全局静音"))
        self._unmute_release_cb.setChecked(config.get("unmute_release_system"))
        self._unmute_release_cb.toggled.connect(
            lambda v: config.set("unmute_release_system", v))
        f2.addRow(self._unmute_release_cb)
        layout.addWidget(self._g2)

        # ═══════ 日志 ═══════
        self._g4 = QGroupBox(_("日志"))
        f4 = QFormLayout(self._g4)
        f4.setSpacing(6)

        self._log_cb = QCheckBox(_("启用操作日志"))
        self._log_cb.setChecked(config.get("log_enabled"))
        self._log_cb.toggled.connect(lambda v: config.set("log_enabled", v))
        f4.addRow(self._log_cb)

        self._log_retain = QComboBox()
        days_opts = [_("7 天"), _("30 天"), _("90 天"), _("永久")]
        self._log_retain.addItems(days_opts)
        idx = {7: 0, 30: 1, 90: 2, 0: 3}.get(config.get("log_retain_days"), 1)
        self._log_retain.setCurrentIndex(idx)
        self._log_retain.currentIndexChanged.connect(self._on_log_retain)
        self._log_retain_label = _("日志保留天数:")
        f4.addRow(self._log_retain_label, self._log_retain)

        h_btns = QHBoxLayout()
        h_btns.setSpacing(8)
        self._btn_log = QPushButton(_("打开日志"))
        self._btn_log.setFixedWidth(120)
        self._btn_log.clicked.connect(lambda: _open_file(config.log_file))
        self._btn_data = QPushButton(_("数据目录"))
        self._btn_data.setFixedWidth(120)
        self._btn_data.clicked.connect(lambda: _open_folder(config.data_dir))
        h_btns.addWidget(self._btn_log)
        h_btns.addWidget(self._btn_data)
        h_btns.addStretch()
        f4.addRow(h_btns)
        layout.addWidget(self._g4)

        # ═══════ 语言 ═══════
        self._g5 = QGroupBox(_("语言"))
        h5 = QHBoxLayout(self._g5)
        self._lang_combo = QComboBox()
        lang_map = {"zh_CN": "简体中文", "zh_TW": "繁體中文", "en": "English"}
        for k, v in lang_map.items():
            self._lang_combo.addItem(v, k)
        self._lang_combo.setCurrentIndex(
            list(lang_map.keys()).index(config.get("language"))
        )
        self._lang_combo.currentIndexChanged.connect(self._on_language)
        h5.addWidget(self._lang_combo)
        h5.addStretch()
        self._restart_btn = QPushButton(_("重启"))
        self._restart_btn.setFixedWidth(80)
        self._restart_btn.clicked.connect(self._on_restart)
        self._restart_btn.setEnabled(False)
        h5.addWidget(self._restart_btn)
        layout.addWidget(self._g5)

        # ═══════ 关于 ═══════
        self._g6 = QGroupBox(_("关于"))
        f6 = QFormLayout(self._g6)
        f6.addRow(_("版本:"), QLabel(f"v{_APP_VERSION}"))
        f6.addRow(_("项目:"), QLabel("github.com/LeeNut-Code/BlueEarKnob"))
        layout.addWidget(self._g6)

        # ═══════ 关闭 ═══════
        layout.addStretch()
        btn_box = QDialogButtonBox(self)
        close_btn = btn_box.addButton(_("关闭"), QDialogButtonBox.RejectRole)
        close_btn.clicked.connect(self.accept)
        layout.addWidget(btn_box)

    # ── Handlers ───────────────────────────────────────────────

    def _on_def_vol(self, v: int):
        config.set("default_restore_vol", v)
        self._def_vol_label.setText(f"{v}%")

    def _on_backup_vol(self, v: int):
        config.set("backup_restore_vol", v)
        self._backup_vol_label.setText(f"{v}%")

    def _on_sync_mode(self, idx: int):
        config.set("unmute_sync_mode", "sync" if idx == 0 else "self")

    def _on_log_retain(self, idx: int):
        days = [7, 30, 90, 0][idx]
        config.set("log_retain_days", days)

    def _on_restart(self):
        """重启程序使语言设置生效"""
        from PyQt5.QtWidgets import QApplication
        import subprocess as sp
        script = getattr(sys, '_MEIPASS', None) and sys.executable or sys.argv[0]
        sp.Popen([sys.executable, script])
        QApplication.instance().quit()

    def _on_language(self, idx: int):
        code = self._lang_combo.itemData(idx)
        self._restart_btn.setEnabled(True)
        if code != config.get("language"):
            config.set("language", code)
            self._retranslate()

    def _retranslate(self):
        """切换语言后刷新所有可见文本"""
        self.setWindowTitle(_("BlueEarKnob 设置"))
        self._g1.setTitle(_("设备"))
        self._reset_mute_cb.setText(_("切换设备时自动取消全部静音"))
        self._g2.setTitle(_("声道控制"))
        self._sync_combo.setItemText(0, _("同步到另一耳"))
        self._sync_combo.setItemText(1, _("恢复自身保存值"))
        self._def_vol_title.setText(_("默认恢复值"))
        self._backup_vol_title.setText(_("备用恢复值"))
        self._unmute_release_cb.setText(_("取消静音时解除系统全局静音"))
        self._g4.setTitle(_("日志"))
        self._log_cb.setText(_("启用操作日志"))
        self._log_retain.setItemText(0, _("7 天"))
        self._log_retain.setItemText(1, _("30 天"))
        self._log_retain.setItemText(2, _("90 天"))
        self._log_retain.setItemText(3, _("永久"))
        self._btn_log.setText(_("打开日志"))
        self._btn_data.setText(_("数据目录"))
        self._g5.setTitle(_("语言"))
        self._restart_btn.setText(_("重启"))
        self._g6.setTitle(_("关于"))

        # 刷新 QFormLayout 的 label 列
        for g in (self._g2, self._g4, self._g6):
            fl = g.findChild(QFormLayout)
            if not fl:
                continue
            for i in range(fl.rowCount()):
                item = fl.itemAt(i, QFormLayout.LabelRole)
                if item and item.widget():
                    item.widget().setText(_(item.widget().text()))
