from collections import deque

from pipeline import Line


class History:
    def __init__(self, max_items: int):
        self._items: deque = deque(maxlen=max_items)
        self.follow = True

    def add(self, line: Line) -> None:
        self._items.append(line)

    def items(self) -> list:
        return list(self._items)

    def set_scroll_position(self, at_bottom: bool) -> None:
        self.follow = at_bottom
