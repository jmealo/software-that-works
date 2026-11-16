"""Tiny in-process store (stands in for the production KV store)."""


class Store:
    def __init__(self):
        self._d = {}

    def has(self, key):
        return key in self._d

    def put(self, key, value):
        self._d[key] = value

    def get(self, key):
        return self._d[key]
