"""Single-threaded event dispatch; scheduled time advances with update(dt)."""

from dataclasses import dataclass
from collections import deque
from itertools import count
from heapq import heappush, heappop
from time import perf_counter
from math import isfinite
import logging


@dataclass
class Event:
    name: str
    data: dict


@dataclass(eq=False)
class Subscription:
    name: str
    callback: object
    priority: int
    once: bool
    owner: object
    active: bool = True


class EventBus:
    def __init__(self):
        self._listeners = {}
        self._queue = deque()
        self._scheduled = []
        self._sequence = count()
        self.time = 0.0
        self.dispatched = self.errors = 0
        self.dispatch_ms = 0.0
        self._depth = 0

    def on(self, name, callback, *, priority=0, owner=None, once=False):
        if not callable(callback):
            raise TypeError("callback must be callable")
        sub = Subscription(name, callback, priority, once, owner)
        items = self._listeners.setdefault(name, [])
        items.append(sub)
        items.sort(key=lambda s: -s.priority)
        return sub

    def once(self, name, callback, **kwargs):
        return self.on(name, callback, once=True, **kwargs)

    def off(self, name, callback=None):
        if isinstance(name, Subscription):
            sub = name
            return self.off(sub.name, sub)
        items = self._listeners.get(name, [])
        removed = 0
        for sub in tuple(items):
            if callback is None or callback is sub or callback == sub.callback:
                sub.active = False
                items.remove(sub)
                removed += 1
        if not items:
            self._listeners.pop(name, None)
        return removed

    def clear_owner(self, owner):
        for items in tuple(self._listeners.values()):
            for sub in tuple(items):
                if sub.owner is owner:
                    self.off(sub)

    def clear(self):
        """Release subscriptions and pending event payloads."""
        for name in tuple(self._listeners):
            self.off(name)
        self._queue.clear()
        self._scheduled.clear()

    def emit(self, topic, **data):
        event = Event(topic, data)
        if self._depth >= 64:
            raise RuntimeError("Event recursion limit reached")
        start = perf_counter()
        self._depth += 1
        self.dispatched += 1
        try:
            for sub in tuple(self._listeners.get(topic, ())):
                if not sub.active:
                    continue
                if sub.once:
                    self.off(sub)
                try:
                    sub.callback(event)
                except Exception:
                    self.errors += 1
                    logging.getLogger(__name__).exception(
                        "Event callback failed: %s", topic
                    )
        finally:
            self._depth -= 1
            self.dispatch_ms = (perf_counter() - start) * 1000
        return event

    def post(self, topic, **data):
        self._queue.append(Event(topic, data))

    def schedule(self, topic, *, delay, **data):
        if not isfinite(delay) or delay < 0:
            raise ValueError("Invalid delay")
        heappush(
            self._scheduled,
            (self.time + delay, next(self._sequence), Event(topic, data)),
        )

    def update(self, dt, *, limit=1024):
        if not isfinite(dt) or dt < 0:
            raise ValueError("Invalid dt")
        self.time += dt
        while self._scheduled and self._scheduled[0][0] <= self.time:
            self._queue.append(heappop(self._scheduled)[2])
        for _ in range(min(limit, len(self._queue))):
            event = self._queue.popleft()
            self.emit(event.name, **event.data)

    def stats(self):
        return dict(
            listeners=sum(map(len, self._listeners.values())),
            types=len(self._listeners),
            dispatched=self.dispatched,
            queued=len(self._queue),
            scheduled=len(self._scheduled),
            errors=self.errors,
            dispatch_ms=self.dispatch_ms,
        )


def publish(source, topic, **data):
    bus = getattr(source, "events", None)
    if bus is not None:
        bus.post(topic, **data)
