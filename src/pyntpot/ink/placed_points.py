"""Points placed so far, and whether one lies near: what keeps strokes and dots apart.

Key type: `PlacedPoints`, which `hatch` and `stipple` fill as they go.

It places nothing itself, and answers one question about one place at a time.
"""

from pyntpot.ink.polyline import Point


class PlacedPoints:
    """The points placed so far, in cells one spacing wide.

    Plain lists, because it is asked once a step for the few points near one
    place, and an array costs more to call than to search.
    """

    def __init__(self, shape: tuple[int, int], cell: float) -> None:
        """An empty plate."""
        self.cell = cell
        self.rows, self.columns = (int(n / cell) + 1 for n in shape)
        self.cells: list[list[Point]] = [[] for _ in range(self.rows * self.columns)]

    def add(self, line: list[Point]) -> None:
        """Place a stroke."""
        for x, y in line:
            self.cells[int(y / self.cell) * self.columns + int(x / self.cell)].append((x, y))

    def near(self, x: float, y: float, gap: float) -> bool:
        """Whether a placed point lies within `gap` of here."""
        first = max(int((x - gap) / self.cell), 0)
        last = min(int((x + gap) / self.cell), self.columns - 1)
        top = max(int((y - gap) / self.cell), 0)
        bottom = min(int((y + gap) / self.cell), self.rows - 1)
        for row in range(top * self.columns, bottom * self.columns + 1, self.columns):
            for cell in self.cells[row + first : row + last + 1]:
                for px, py in cell:
                    if (px - x) ** 2 + (py - y) ** 2 < gap * gap:
                        return True
        return False
