"""
core/config.py — 设置管理器

保存/加载 config.json，提供默认值。
数据目录默认 ~/.blueearknob，可在设置中自定义。
"""

import json
import logging
import os

logger = logging.getLogger(__name__)

_DEFAULT_DIR = r"C:\ProgramData\BlueEarKnob"

_DEFAULT_CONFIG = {
    # 常规
    "auto_start": False,

    # 设备
    "reset_mute_on_switch": True,

    # 声道控制
    "unmute_sync_mode": "sync",
    "default_restore_vol": 50,
    "unmute_release_system": True,
    "backup_restore_vol": 30,

    # 日志
    "log_enabled": True,
    "log_retain_days": 30,

    # 数据
    # 数据存放目录固定为 C:\ProgramData\BlueEarKnob，不可更改

    # 语言
    "language": "zh_CN",
}


class Config:
    def __init__(self):
        self._data: dict = _DEFAULT_CONFIG.copy()
        self._load()

    # ── 属性 ────────────────────────────────────────────────────

    @property
    def data_dir(self) -> str:
        return _DEFAULT_DIR

    @property
    def state_file(self) -> str:
        return os.path.join(_DEFAULT_DIR, "state.json")

    @property
    def log_file(self) -> str:
        return os.path.join(_DEFAULT_DIR, "operations.log")

    # ── 读写 ────────────────────────────────────────────────────

    def get(self, key: str):
        return self._data.get(key, _DEFAULT_CONFIG.get(key))

    def set(self, key: str, value):
        self._data[key] = value
        self._save()

    def __getitem__(self, key: str):
        return self.get(key)

    def __setitem__(self, key: str, value):
        self.set(key, value)

    # ── 持久化 ──────────────────────────────────────────────────

    @property
    def _config_file(self) -> str:
        return os.path.join(_DEFAULT_DIR, "config.json")

    def _load(self):
        try:
            cfg = self._config_file
            if os.path.isfile(cfg):
                with open(cfg, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self._data = {**_DEFAULT_CONFIG, **saved}
                logger.info("设置已加载: %s", cfg)
        except Exception as e:
            logger.warning("加载设置失败: %s", e)

    def _save(self):
        try:
            os.makedirs(self.data_dir, exist_ok=True)
            cfg = self._config_file
            with open(cfg, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
            logger.debug("设置已保存")
        except Exception as e:
            logger.warning("保存设置失败: %s", e)


config = Config()
