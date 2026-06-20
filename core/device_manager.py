"""
core/device_manager.py - 音频设备枚举与管理

通过 pycaw 枚举 Windows 音频设备，管理设备选择与热插拔检测。

依赖: pycaw, comtypes
"""

import logging
from dataclasses import dataclass
from typing import Callable, Optional

from pycaw.constants import AudioDeviceState
from pycaw.pycaw import AudioUtilities

logger = logging.getLogger(__name__)


@dataclass
class AudioDevice:
    """音频设备信息

    Attributes:
        id: 设备唯一标识
        name: 设备友好名称
        channel_count: 声道数（默认 2，选中设备后刷新）
    """
    id: str
    name: str
    channel_count: int = 2


class DeviceManager:
    """音频设备管理器

    枚举系统中的音频设备，提供设备列表、选择和变更检测能力。
    使用 QTimer 轮询策略实现热插拔检测。

    Usage:
        mgr = DeviceManager()
        devices = mgr.get_devices()
        if devices:
            mgr.select_device(devices[0].id)
    """

    def __init__(self):
        self._devices: list[AudioDevice] = []
        self._selected_device: Optional[AudioDevice] = None
        self._callback: Optional[Callable[[], None]] = None
        self._last_device_ids: set[str] = set()

    # ------------------------------------------------------------------
    # 设备枚举
    # ------------------------------------------------------------------

    def get_devices(self) -> list[AudioDevice]:
        """枚举系统中所有活跃的音频设备

        Returns:
            音频设备列表（可能为空）
        """
        self._devices.clear()
        try:
            all_devices = AudioUtilities.GetAllDevices()
            for dev in all_devices:
                if dev.state != AudioDeviceState.Active:
                    continue

                name = getattr(dev, 'FriendlyName', None) or getattr(dev, 'name', '未知设备')
                audio_dev = AudioDevice(
                    id=dev.id,
                    name=name,
                    channel_count=2,
                )
                self._devices.append(audio_dev)
                logger.debug("发现音频设备: %s", name)

        except Exception as e:
            logger.error("枚举音频设备失败: %s", e)

        return self._devices.copy()

    # ------------------------------------------------------------------
    # 设备选择
    # ------------------------------------------------------------------

    def select_device(self, device_id: str) -> bool:
        """选中指定设备

        Args:
            device_id: 设备 ID

        Returns:
            是否成功选中
        """
        for dev in self._devices:
            if dev.id == device_id:
                self._selected_device = dev
                logger.info("选中设备: %s", dev.name)
                return True
        logger.warning("设备 %s 不在当前列表中", device_id)
        return False

    def get_selected_device(self) -> Optional[AudioDevice]:
        """获取当前选中的设备"""
        return self._selected_device

    # ------------------------------------------------------------------
    # 刷新与热插拔检测
    # ------------------------------------------------------------------

    def refresh(self) -> list[AudioDevice]:
        """刷新设备列表，检测设备变更

        与上次列表对比，若有变化则：
        1. 清空已断开设备的选中状态
        2. 触发注册的回调

        Returns:
            最新的音频设备列表
        """
        new_devices = self.get_devices()
        new_ids = {d.id for d in new_devices}

        if new_ids != self._last_device_ids:
            self._last_device_ids = new_ids

            # 已选设备不在新列表中 → 已断开
            if self._selected_device and self._selected_device.id not in new_ids:
                logger.info("已选设备已断开: %s", self._selected_device.name)
                self._selected_device = None

            # 通知外部
            if self._callback:
                self._callback()

        return new_devices

    def set_device_change_callback(self, callback: Callable[[], None]):
        """注册设备列表变更回调

        设备插拔、断开重连等事件发生时调用此回调。
        通常由外部将 QTimer 连接到 refresh，然后触发此回调。
        """
        self._callback = callback