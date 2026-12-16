"""Ошибки provider v0 с закрытыми кодами (без секретов/тел запросов)."""
from __future__ import annotations


class ProviderError(Exception):
    def __init__(self, message: str, code: str = "BAD_REQUEST", status: int = 400):
        super().__init__(message)
        self.code = code
        self.status = status


class LawError(ProviderError):
    def __init__(self, message: str, code: str = "LAW_ERROR", status: int = 500):
        super().__init__(message, code, status)
