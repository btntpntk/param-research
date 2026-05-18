from __future__ import annotations

from typing import Any, TypeVar

T = TypeVar("T")
E = TypeVar("E")


class CompileError(Exception):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.message = message
        self.details = details or {}


class Ok[T, E]:
    def __init__(self, value: T):
        self.value = value
        self.is_ok = True

    def unwrap(self) -> T:
        return self.value

    @property
    def error(self) -> E:  # pragma: no cover
        raise RuntimeError("Ok has no error")


class Err[T, E]:
    def __init__(self, error_value: E):
        self.error_value = error_value
        self.is_ok = False

    def unwrap(self) -> T:
        raise RuntimeError(str(self.error_value))

    @property
    def error(self) -> E:
        return self.error_value


Result = Ok[T, E] | Err[T, E]
