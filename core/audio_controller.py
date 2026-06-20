"""
core/audio_controller.py - Windows Core Audio API 音频控制封装

封装 IAudioEndpointVolume API，实现对音频设备的左右声道独立控制。
支持总音量与声道音量之间的比例关系保持、延迟初始化、降级检测。

依赖: pycaw, comtypes
"""

import logging
from typing import Optional

import comtypes
from comtypes import POINTER
from pycaw.pycaw import AudioUtilities
# COM 上下文常量 (CLSCTX_INPROC_SERVER | CLSCTX_INPROC_HANDLER | CLSCTX_LOCAL_SERVER | CLSCTX_REMOTE_SERVER)
CLSCTX_ALL = 23
from pycaw.api.endpointvolume import IAudioEndpointVolume

logger = logging.getLogger(__name__)


class AudioController:
    """音频控制器

    通过 Windows IAudioEndpointVolume API 控制音频设备的声道音量。
    延迟初始化：构造时不访问 COM，首次调用 set_device() 时初始化。

    Usage:
        ctrl = AudioController()
        if ctrl.set_device(device_id):
            ctrl.set_channel_volume(0, 0.8)  # 左耳 80%
            ctrl.set_channel_volume(1, 0.4)  # 右耳 40%
            vol = ctrl.get_current_volumes()  # [0.8, 0.4]
    """

    def __init__(self):
        self._device_id: Optional[str] = None
        self._endpoint_volume: Optional[IAudioEndpointVolume] = None
        self._channel_count: int = 0
        self._is_stereo: bool = False
        self._initialized: bool = False
        self._volume_range: tuple[float, float, float] = (-96.0, 0.0, 1.0)

        # 当前各声道的比例系数（左/右平衡关系）
        # 初始都是 1.0，用户通过左右声道滑块改变比例
        # 总音量变化时按比例应用到各声道
        self._channel_ratios: list[float] = []

    # ------------------------------------------------------------------
    # 设备绑定
    # ------------------------------------------------------------------

    def set_device(self, device_id: str) -> bool:
        """绑定到指定音频设备并初始化 COM 接口

        Args:
            device_id: 设备 ID（来自 DeviceManager）

        Returns:
            是否成功绑定（失败时自动降级，is_stereo() 返回 False）
        """
        self._release()

        try:
            enumerator = AudioUtilities.GetDeviceEnumerator()
            device = enumerator.GetDevice(device_id)

            # Activate → IAudioEndpointVolume
            epv_ptr = device.Activate(
                IAudioEndpointVolume._iid_,
                CLSCTX_ALL,
                None,
            )
            self._endpoint_volume = comtypes.cast(
                epv_ptr, POINTER(IAudioEndpointVolume)
            )

            # 获取声道数
            self._channel_count = self._endpoint_volume.GetChannelCount()
            self._is_stereo = self._channel_count >= 2
            self._device_id = device_id
            self._initialized = True

            # 获取音量范围
            try:
                # GetVolumeRange returns (min_level, max_level, increment)
                self._volume_range = self._endpoint_volume.GetVolumeRange()
            except Exception:
                self._volume_range = (-96.0, 0.0, 1.0)

            # 重置声道比例
            self._channel_ratios = [1.0] * self._channel_count

            logger.info(
                "设备绑定成功: %s, 声道数: %d, 音量范围: %.1f~%.1f dB",
                device_id, self._channel_count,
                self._volume_range[0], self._volume_range[1],
            )
            return True

        except Exception as e:
            logger.error("设备绑定失败 (%s): %s", device_id, e)
            self._is_stereo = False
            self._initialized = False
            return False

    # ------------------------------------------------------------------
    # 默认设备（自动绑定系统默认播放设备）
    # ------------------------------------------------------------------

    def set_default_device(self) -> tuple:
        """自动绑定到系统默认音频播放设备

        Returns:
            (成功与否, 设备名称, 声道数)
        """
        self._release()

        try:
            from pycaw.pycaw import AudioUtilities
            speakers = AudioUtilities.GetSpeakers()
            name = speakers.FriendlyName

            self._endpoint_volume = speakers.EndpointVolume

            self._channel_count = self._endpoint_volume.GetChannelCount()
            self._is_stereo = self._channel_count >= 2
            self._initialized = True

            try:
                self._volume_range = self._endpoint_volume.GetVolumeRange()
            except Exception:
                self._volume_range = (-96.0, 0.0, 1.0)

            self._channel_ratios = [1.0] * self._channel_count

            logger.info(
                "默认设备绑定: %s, 声道数: %d, 音量范围: %.1f~%.1f dB",
                name, self._channel_count,
                self._volume_range[0], self._volume_range[1],
            )
            return (True, name, self._channel_count)

        except Exception as e:
            logger.error("默认设备绑定失败: %s", e)
            self._is_stereo = False
            self._initialized = False
            return (False, "", 0)

    # ------------------------------------------------------------------
    # 声道控制
    # ------------------------------------------------------------------

    def set_channel_volume(self, channel: int, value: float) -> bool:
        """设置指定声道音量

        Args:
            channel: 声道索引（0=左, 1=右）
            value: 音量值 0.0–1.0（scalar）

        Returns:
            是否设置成功
        """
        if not self._initialized or self._endpoint_volume is None:
            return False
        if channel >= self._channel_count:
            return False

        value = max(0.0, min(1.0, value))
        try:
            level_db = self._scalar_to_db(value)
            self._endpoint_volume.SetChannelVolumeLevel(
                channel, level_db, None
            )

            # 更新比例系数（值为 0 时不更新，保留上次比例以便恢复）
            if value > 0.01:
                master_val = self._get_master_scalar()
                self._channel_ratios[channel] = (
                    value / max(master_val, 0.01) if master_val > 0 else 1.0
                )
            return True
        except Exception as e:
            logger.warning("设置声道 %d 音量失败: %s", channel, e)
            return False

    def get_channel_volume(self, channel: int) -> float:
        """获取指定声道音量

        Returns:
            音量值 0.0–1.0（scalar），失败返回 0.0
        """
        if not self._initialized or self._endpoint_volume is None:
            return 0.0
        if channel >= self._channel_count:
            return 0.0
        try:
            level_db = self._endpoint_volume.GetChannelVolumeLevel(channel)
            return self._db_to_scalar(level_db)
        except Exception:
            return 0.0

    def set_master_volume(self, value: float) -> bool:
        """设置总音量，保持当前左右声道比例

        例如：左 80% 右 40% → ratio = [1.0, 0.5]
        总音量设 50% → 左 50% 右 25%

        Args:
            value: 音量值 0.0–1.0（scalar）

        Returns:
            是否设置成功
        """
        if not self._initialized or self._endpoint_volume is None:
            return False

        value = max(0.0, min(1.0, value))
        try:
            for ch in range(self._channel_count):
                ch_val = max(0.0, min(1.0, value * self._channel_ratios[ch]))
                level_db = self._scalar_to_db(ch_val)
                self._endpoint_volume.SetChannelVolumeLevel(
                    ch, level_db, None
                )
            return True
        except Exception as e:
            logger.warning("设置总音量失败: %s", e)
            return False

    def get_master_volume(self) -> float:
        """获取总音量（各声道音量的最大值）

        Returns:
            音量值 0.0–1.0（scalar），失败返回 0.0
        """
        return self._get_master_scalar()

    # ------------------------------------------------------------------
    # 查询
    # ------------------------------------------------------------------

    def get_channel_count(self) -> int:
        """获取声道数"""
        return self._channel_count if self._initialized else 0

    def is_stereo(self) -> bool:
        """是否立体声设备（声道数 >= 2）"""
        return self._is_stereo

    def get_mute(self) -> bool:
        """获取系统全局静音状态"""
        if not self._initialized or self._endpoint_volume is None:
            return False
        try:
            return bool(self._endpoint_volume.GetMute())
        except Exception:
            return False

    def set_mute(self, muted: bool) -> bool:
        """设置系统全局静音"""
        if not self._initialized or self._endpoint_volume is None:
            return False
        try:
            self._endpoint_volume.SetMute(bool(muted), None)
            return True
        except Exception as e:
            logger.warning("设置全局静音失败: %s", e)
            return False

    def get_current_volumes(self) -> list[float]:
        """获取所有声道的当前音量

        Returns:
            各声道音量列表（0.0–1.0），未初始化时返回 []
        """
        if not self._initialized or self._endpoint_volume is None:
            return []
        try:
            return [
                self._db_to_scalar(
                    self._endpoint_volume.GetChannelVolumeLevel(ch)
                )
                for ch in range(self._channel_count)
            ]
        except Exception:
            return []

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _get_master_scalar(self) -> float:
        """获取当前总音量的标量值（各声道最大值）"""
        try:
            volumes = [
                self._db_to_scalar(
                    self._endpoint_volume.GetChannelVolumeLevel(ch)
                )
                for ch in range(self._channel_count)
            ]
            return max(volumes) if volumes else 0.0
        except Exception:
            return 0.0

    def _scalar_to_db(self, scalar: float) -> float:
        """将 0.0–1.0 标量值转换为 dB 值"""
        min_db, max_db, _ = self._volume_range
        return min_db + scalar * (max_db - min_db)

    def _db_to_scalar(self, level_db: float) -> float:
        """将 dB 值转换为 0.0–1.0 标量值"""
        min_db, max_db, _ = self._volume_range
        if max_db - min_db == 0:
            return 0.0
        return max(0.0, min(1.0, (level_db - min_db) / (max_db - min_db)))

    def _release(self):
        """释放 COM 接口资源"""
        self._endpoint_volume = None
        self._initialized = False
        self._device_id = None
        self._channel_count = 0
        self._is_stereo = False
        self._channel_ratios = []
