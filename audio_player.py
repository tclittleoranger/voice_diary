"""音频播放引擎：PyAV 解码，sounddevice 输出。

解码后的音频统一为 44.1 kHz 单声道 float32 PCM。
倍速通过重采样实现，因此会像磁带快放一样同时改变音高。
"""

import threading
from pathlib import Path

import av
import numpy as np
import sounddevice as sd

SAMPLE_RATE = 44100


class AudioPlayerError(RuntimeError):
    """播放器无法加载或播放音频。"""


def _resample_for_speed(pcm: np.ndarray, speed: float) -> np.ndarray:
    if speed <= 0:
        raise ValueError("播放速度必须大于 0")
    if pcm.size == 0:
        return pcm.astype(np.float32, copy=True)
    if abs(speed - 1.0) < 1e-9:
        return pcm.astype(np.float32, copy=False)

    output_size = max(1, int(round(len(pcm) / speed)))
    positions = np.arange(output_size, dtype=np.float64) * speed
    index0 = np.minimum(positions.astype(np.int64), len(pcm) - 1)
    index1 = np.minimum(index0 + 1, len(pcm) - 1)
    fraction = (positions - index0).astype(np.float32)
    output = pcm[index0] * (1.0 - fraction) + pcm[index1] * fraction
    return output.astype(np.float32, copy=False)


def decode_audio(path: str | Path) -> np.ndarray:
    """把音频文件解码为 44.1 kHz 单声道 float32 PCM。

    逐包解码，遇到损坏的数据包时跳过并继续，避免一个坏帧导致整个录音无法播放。
    """
    chunks = []
    last_error = None
    try:
        with av.open(str(path)) as container:
            stream = next(
                (item for item in container.streams if item.type == "audio"),
                None,
            )
            if stream is None:
                raise AudioPlayerError("文件中没有音频轨道")

            resampler = av.AudioResampler(
                format="flt",
                layout="mono",
                rate=SAMPLE_RATE,
            )
            for packet in container.demux(stream):
                if packet.size == 0:
                    continue
                try:
                    frames = stream.codec_context.decode(packet)
                except Exception as exc:
                    last_error = exc
                    continue
                for frame in frames:
                    for resampled in resampler.resample(frame):
                        chunks.append(resampled.to_ndarray().reshape(-1))

            try:
                flushed_frames = stream.codec_context.decode(None)
            except Exception:
                flushed_frames = []
            for frame in flushed_frames:
                for resampled in resampler.resample(frame):
                    chunks.append(resampled.to_ndarray().reshape(-1))
            for resampled in resampler.resample(None):
                chunks.append(resampled.to_ndarray().reshape(-1))
    except AudioPlayerError:
        raise
    except Exception as exc:
        raise AudioPlayerError(str(exc)) from exc

    if not chunks:
        if last_error is not None:
            raise AudioPlayerError(str(last_error))
        return np.zeros(0, dtype=np.float32)
    pcm = np.concatenate(chunks).astype(np.float32, copy=False)
    return np.clip(pcm, -1.0, 1.0)


class AudioPlayer:
    """一次播放一个音频文件，支持暂停、定位和倍速。"""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stream = None
        self._source: np.ndarray | None = None
        self._pcm: np.ndarray | None = None
        self._speed = 1.0
        self._duration = 0.0
        self._index = 0
        self._playing = False
        self._finished = False
        self._closed = False

    @property
    def has_audio(self) -> bool:
        with self._lock:
            return self._source is not None and self._duration > 0

    @property
    def duration(self) -> float:
        with self._lock:
            return self._duration

    @property
    def speed(self) -> float:
        with self._lock:
            return self._speed

    @property
    def playing(self) -> bool:
        with self._lock:
            return self._playing

    @property
    def finished(self) -> bool:
        with self._lock:
            return self._finished

    @property
    def position(self) -> float:
        with self._lock:
            if self._pcm is None:
                return 0.0
            return min(
                self._duration,
                (self._index / SAMPLE_RATE) * self._speed,
            )

    def load(self, path: str | Path) -> None:
        """解码音频文件并替换当前曲目。"""
        if self._closed:
            raise AudioPlayerError("播放器已关闭")

        pcm = decode_audio(path)
        if pcm.size == 0:
            raise AudioPlayerError("音频文件为空")

        with self._lock:
            speed = self._speed
        scaled = _resample_for_speed(pcm, speed)

        self._detach_stream()
        with self._lock:
            self._source = pcm
            self._pcm = scaled
            self._duration = len(pcm) / SAMPLE_RATE
            self._index = 0
            self._finished = False

    def unload(self) -> None:
        self._detach_stream()
        with self._lock:
            self._source = None
            self._pcm = None
            self._duration = 0.0
            self._index = 0
            self._finished = False

    def play(self) -> None:
        if self._closed:
            raise AudioPlayerError("播放器已关闭")

        with self._lock:
            if self._source is None or self._pcm is None:
                raise AudioPlayerError("没有加载音频")
            if self._finished or self._index >= len(self._pcm):
                self._index = 0
            self._finished = False
            stream = self._stream
            if stream is not None and stream.active and not stream.closed:
                self._playing = True
                return
            self._stream = None

        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass

        new_stream = sd.OutputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="float32",
            callback=self._callback,
        )
        with self._lock:
            self._stream = new_stream
            self._playing = True
        try:
            new_stream.start()
        except Exception as exc:
            with self._lock:
                self._stream = None
                self._playing = False
            try:
                new_stream.close()
            except Exception:
                pass
            raise AudioPlayerError(str(exc)) from exc

    def pause(self) -> None:
        with self._lock:
            if self._playing:
                self._playing = False

    def seek(self, seconds: float) -> None:
        """按原始音频时间定位，单位秒。"""
        with self._lock:
            if self._pcm is None:
                return
            seconds = max(0.0, min(float(seconds), self._duration))
            if seconds >= self._duration - 1e-3:
                self._index = len(self._pcm)
                self._finished = True
                self._playing = False
            else:
                self._index = min(
                    len(self._pcm) - 1,
                    max(0, int(seconds * SAMPLE_RATE / self._speed)),
                )
                self._finished = False

    def set_speed(self, speed: float) -> None:
        if speed <= 0:
            raise ValueError("播放速度必须大于 0")
        with self._lock:
            if abs(speed - self._speed) < 1e-9:
                return
            source = self._source
            if source is None or self._pcm is None:
                self._speed = speed
                return

        new_pcm = _resample_for_speed(source, speed)
        with self._lock:
            if self._source is not source:
                return
            if self._finished:
                self._speed = speed
                self._pcm = new_pcm
                self._index = len(new_pcm)
                return
            current_source_position = min(
                self._duration,
                (self._index / SAMPLE_RATE) * self._speed,
            )
            self._speed = speed
            self._pcm = new_pcm
            self._index = min(
                len(new_pcm) - 1,
                max(0, int(current_source_position * SAMPLE_RATE / speed)),
            )
            self._finished = False

    def stop(self) -> None:
        with self._lock:
            self._index = 0
            self._playing = False
            self._finished = False
        self._detach_stream()

    def close(self) -> None:
        if self._closed:
            return
        self._detach_stream()
        with self._lock:
            self._closed = True
            self._source = None
            self._pcm = None
            self._duration = 0.0
            self._index = 0
            self._playing = False
            self._finished = False

    def _detach_stream(self) -> None:
        with self._lock:
            stream = self._stream
            self._stream = None
            self._playing = False
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass

    def _callback(self, outdata, frames, time_info, status) -> None:
        stop_after = False
        with self._lock:
            if not self._playing or self._pcm is None:
                outdata.fill(0.0)
                return

            pcm = self._pcm
            start = self._index
            remaining = len(pcm) - start
            if remaining <= 0:
                outdata.fill(0.0)
                self._playing = False
                self._finished = True
                stop_after = True
            else:
                count = min(frames, remaining)
                outdata[:count, 0] = pcm[start:start + count]
                if count < frames:
                    outdata[count:, 0] = 0.0
                    self._index = len(pcm)
                    self._playing = False
                    self._finished = True
                    stop_after = True
                else:
                    self._index = start + count

        if stop_after:
            raise sd.CallbackStop
