from .eventbus import publish

"""General-purpose audio playback using pygame's mixer; main-thread API."""
from pathlib import Path
from collections import deque
from time import monotonic
import warnings
import pygame


def _volume(value):
    return max(0.0, min(1.0, float(value)))


class Controls:
    def _init_controls(self):
        self.pan = 0.0
        self.envelope = 1.0
        self._fade = None
        self._started = monotonic()
        self._paused_at = None
        self._offset = 0.0

    def get_position(self):
        return max(
            0.0,
            (self._paused_at if self._paused_at is not None else monotonic())
            - self._started
            + self._offset,
        )

    def get_duration(self):
        return self.duration

    def fade_to(self, value, seconds, *, stop=False):
        self._fade = (
            self.envelope,
            _volume(value),
            max(0.0, float(seconds)),
            0.0,
            stop,
        )
        if seconds <= 0:
            self._tick_fade(0)

    def _tick_fade(self, dt):
        if self._fade is None or self.paused:
            return
        a, b, total, elapsed, stop = self._fade
        elapsed += max(0.0, dt)
        t = min(1.0, elapsed / total) if total else 1.0
        self.envelope = a + (b - a) * t
        self._apply()
        self._fade = None if t == 1 else (a, b, total, elapsed, stop)
        if t == 1 and stop:
            self.stop()

    def _pause_clock(self):
        if self._paused_at is None:
            self._paused_at = monotonic()

    def _resume_clock(self):
        if self._paused_at is not None:
            self._started += monotonic() - self._paused_at
            self._paused_at = None


class Playback(Controls):
    def __init__(self, manager, index, bus, volume, priority):
        self.manager, self.index, self.bus = manager, index, bus
        self.volume, self.priority = _volume(volume), priority
        self.paused = False
        self._init_controls()
        self.duration = None

    def is_playing(self):
        return (
            self.manager.available
            and self.manager.voices.get(self.index) is self
            and self.manager.mixer.Channel(self.index).get_busy()
        )

    def _apply(self):
        if self.is_playing():
            gain = self.volume * self.envelope * self.manager.gain(self.bus)
            self.manager.mixer.Channel(self.index).set_volume(
                gain * (1 - max(0, self.pan)), gain * (1 + min(0, self.pan))
            )

    def set_volume(self, value):
        self.volume = _volume(value)
        self._apply()

    def pause(self):
        if self.is_playing():
            self.manager.mixer.Channel(self.index).pause()
            self.paused = True
            self._pause_clock()

    def resume(self):
        if self.is_playing():
            self.manager.mixer.Channel(self.index).unpause()
            self.paused = False
            self._resume_clock()

    def set_pan(self, value):
        self.pan = max(-1.0, min(1.0, float(value)))
        self._apply()

    def stop(self, fade=0):
        if fade > 0 and self.is_playing() and not self.paused:
            self.fade_to(0, fade, stop=True)
            return
        if self.manager.voices.get(self.index) is self:
            if self.manager.available:
                self.manager.mixer.Channel(self.index).stop()
            self.manager.voices.pop(self.index, None)
            self.paused = False
            self.manager._emit("stopped", self)


class MusicPlayer(Controls):
    def __init__(self, manager):
        self.manager = manager
        self.bus = "music"
        self.volume = 1.0
        self.paused = False
        self.source = None
        self._init_controls()
        self.duration = None
        self.queue = deque()

    def _apply(self):
        if self.manager.available:
            self.manager.mixer.music.set_volume(
                self.volume * self.envelope * self.manager.gain(self.bus)
            )

    def play(
        self, source, *, loop=False, volume=1.0, bus="music", fade=0, duration=None
    ):
        self.manager.require()
        self.manager.gain(bus)
        path = self.manager.music_path(source)
        self.stop()
        self.manager.mixer.music.load(str(path))
        self._init_controls()
        self.duration = duration
        self.envelope = 0.0 if fade > 0 else 1.0
        self.bus, self.volume = bus, _volume(volume)
        self._apply()
        self.manager.mixer.music.play(-1 if loop else 0)
        self.source = path
        if fade > 0:
            self.fade_to(1, fade)
        self.manager._emit("started", self)

    def set_volume(self, value):
        self.volume = _volume(value)
        self._apply()

    def is_playing(self):
        return (
            self.manager.available
            and self.source is not None
            and (self.paused or self.manager.mixer.music.get_busy())
        )

    def pause(self):
        if self.is_playing():
            self.manager.mixer.music.pause()
            self.paused = True
            self._pause_clock()

    def resume(self):
        if self.manager.available and self.paused:
            self.manager.mixer.music.unpause()
            self.paused = False
            self._resume_clock()

    def seek(self, seconds):
        if not self.is_playing():
            raise RuntimeError("No active music")
        seconds = max(0.0, float(seconds))
        self.manager.mixer.music.set_pos(seconds)
        self._offset = seconds
        self._started = monotonic()
        self._paused_at = self._started if self.paused else None

    def enqueue(self, source, **kwargs):
        self.queue.append((source, kwargs))

    def stop(self, fade=0):
        if fade > 0 and self.is_playing() and not self.paused:
            self.fade_to(0, fade, stop=True)
            return
        self.queue.clear()
        active = self.source is not None
        if self.manager.available and self.source is not None:
            self.manager.mixer.music.stop()
            self.manager.mixer.music.unload()
        self.source = None
        self.paused = False
        if active:
            self.manager._emit("stopped", self)


class AudioManager:
    """One manager per pygame mixer. Buses are logical volume groups."""

    def __init__(self, assets=None, *, channels=32, mixer=None):
        if channels < 1:
            raise ValueError("channels must be positive")
        self.assets = assets
        self.mixer = mixer if mixer is not None else pygame.mixer
        self.channels = channels
        self.voices = {}
        self.muted = set()
        self.listeners = {}
        self._events = deque()
        self.buses = {"master": 1.0, "music": 1.0, "sfx": 1.0}
        self.music = MusicPlayer(self)
        self.error = None
        self._owns_mixer = False
        self._closed = False
        try:
            if not self.mixer.get_init():
                self.mixer.init()
                self._owns_mixer = True
            self.mixer.set_num_channels(channels)
        except pygame.error as exc:
            self.error = str(exc)

    @property
    def available(self):
        return not self._closed and self.error is None and bool(self.mixer.get_init())

    def require(self):
        if not self.available:
            raise RuntimeError(
                f"Audio unavailable: {self.error or 'mixer not initialized'}"
            )

    def create_bus(self, name, *, volume=1.0):
        if name in self.buses:
            raise ValueError(f"Bus already exists: {name}")
        self.buses[name] = _volume(volume)

    def gain(self, bus):
        if bus not in self.buses:
            raise KeyError(bus)
        if bus in self.muted or "master" in self.muted:
            return 0.0
        return self.buses["master"] * (1.0 if bus == "master" else self.buses[bus])

    def set_volume(self, bus, value):
        if bus not in self.buses:
            raise KeyError(bus)
        self.buses[bus] = _volume(value)
        for voice in self.voices.values():
            voice._apply()
        self.music._apply()

    def on(self, event, callback):
        self.listeners.setdefault(event, []).append(callback)
        return callback

    def off(self, event, callback):
        self.listeners.get(event, []).remove(callback)

    def _emit(self, event, voice):
        self._events.append((event, voice))
        publish(self, "audio." + event, playback=voice)

    def mute(self, bus="master", muted=True):
        if bus not in self.buses:
            raise KeyError(bus)
        if muted:
            self.muted.add(bus)
        else:
            self.muted.discard(bus)
        self.set_volume(bus, self.buses[bus])

    def unmute(self, bus="master"):
        self.mute(bus, False)

    def _bus_action(self, bus, action):
        self.gain(bus)
        for voice in list(self.voices.values()):
            if bus == "master" or voice.bus == bus:
                getattr(voice, action)()
        if bus == "master" or self.music.bus == bus:
            getattr(self.music, action)()

    def pause_bus(self, bus="master"):
        self._bus_action(bus, "pause")

    def resume_bus(self, bus="master"):
        self._bus_action(bus, "resume")

    def stop_bus(self, bus="master"):
        self._bus_action(bus, "stop")

    def music_path(self, source):
        if isinstance(source, str) and self.assets and source in self.assets.registry:
            asset = self.assets.registry[source]
            if asset.kind != "music":
                raise ValueError("Streaming asset must have type=music")
            return asset.path
        return Path(source)

    def play(
        self, source, *, bus="sfx", volume=1.0, loop=False, priority=0, fade=0, pan=0
    ):
        self.require()
        gain = self.gain(bus)
        self._reap()
        index = next(
            (
                i
                for i in range(self.channels)
                if i not in self.voices and not self.mixer.Channel(i).get_busy()
            ),
            None,
        )
        if index is None:
            victim = min(self.voices.values(), key=lambda v: v.priority, default=None)
            if victim is None or victim.priority >= priority:
                return None
            index = victim.index
        if isinstance(source, str) and self.assets and source in self.assets.registry:
            if self.assets.registry[source].kind != "sound":
                raise ValueError("Playback asset must have type=sound")
            sound = self.assets.get(source)
        elif isinstance(source, (str, Path)):
            sound = self.mixer.Sound(str(source))
        else:
            sound = source
        if index in self.voices:
            self.voices[index].stop()
        channel = self.mixer.Channel(index)
        voice = Playback(self, index, bus, volume, priority)
        channel.play(sound, loops=-1 if loop else 0)
        self.voices[index] = voice
        voice.duration = sound.get_length()
        voice.pan = max(-1.0, min(1.0, float(pan)))
        voice.envelope = 0.0 if fade > 0 else 1.0
        voice._apply()
        if fade > 0:
            voice.fade_to(1, fade)
        self._emit("started", voice)
        return voice

    def _reap(self):
        for index, voice in list(self.voices.items()):
            if not voice.is_playing():
                self.voices.pop(index, None)
                self._emit("finished", voice)

    def update(self, dt=0):
        self._reap()
        for voice in list(self.voices.values()):
            voice._tick_fade(dt)
        self.music._tick_fade(dt)
        if self.music.source is not None and not self.music.is_playing():
            pending = self.music.queue.copy()
            self.music.stop()
            self._emit("finished", self.music)
            self.music.queue = pending
        if self.available and self.music.source is None and self.music.queue:
            source, kwargs = self.music.queue.popleft()
            pending = self.music.queue.copy()
            try:
                self.music.play(source, **kwargs)
            except Exception as exc:
                self.error_message = str(exc)
                self._emit("error", exc)
            self.music.queue = pending
        for _ in range(len(self._events)):
            event, voice = self._events.popleft()
            for callback in tuple(self.listeners.get(event, ())):
                try:
                    callback(voice)
                except Exception as exc:
                    warnings.warn(f"Audio callback: {exc}", RuntimeWarning)

    def shutdown(self):
        if self._closed:
            return
        for voice in list(self.voices.values()):
            voice.stop()
        self.music.stop()
        if self._owns_mixer and self.mixer.get_init():
            self.mixer.quit()
        self._closed = True
        self._events.clear()
        self.listeners.clear()
