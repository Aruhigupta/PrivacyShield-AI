from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from secrets import token_hex
from threading import RLock
from time import monotonic
from uuid import UUID, uuid4

from .config import SESSION_TTL


class SessionExpired(ValueError):
    pass


class SessionCapacity(ValueError):
    pass


@dataclass
class Session:
    namespace: str = field(default_factory=lambda: token_hex(5).upper())
    values: dict[str, str] = field(default_factory=dict)
    tokens: dict[tuple[str, str], str] = field(default_factory=dict)
    counters: dict[str, int] = field(default_factory=dict)
    touched: float = field(default_factory=monotonic)


class SessionStore:
    def __init__(self):
        self._sessions: dict[UUID, Session] = {}
        self._lock = RLock()

    def prune(self):
        with self._lock:
            cutoff = monotonic() - SESSION_TTL
            for key in [key for key, record in self._sessions.items() if record.touched <= cutoff]:
                del self._sessions[key]

    def create(self) -> UUID:
        with self._lock:
            self.prune()
            if len(self._sessions) >= 24:
                raise SessionCapacity()
            key = uuid4()
            self._sessions[key] = Session()
            return key

    @contextmanager
    def use(self, key: UUID) -> Iterator[Session]:
        with self._lock:
            self.prune()
            record = self._sessions.get(key)
            if record is None:
                raise SessionExpired()
            record.touched = monotonic()
            yield record

    def clear(self, key: UUID):
        with self._lock:
            self._sessions.pop(key, None)

    def clear_all(self):
        with self._lock:
            self._sessions.clear()
