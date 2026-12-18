"""Line-crossing logic. Plain Python, so it can be tested without a GPU."""
from collections import Counter


def _side(a, b, p):
    """Positive on one side of line a->b, negative on the other, 0 on it."""
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _crossed(a, b, p, q):
    """True if the step p->q cuts through the segment a-b."""
    d1, d2 = _side(a, b, p), _side(a, b, q)
    d3, d4 = _side(p, q, a), _side(p, q, b)
    return (d1 < 0 <= d2 or d2 <= 0 < d1) and d3 * d4 <= 0


class LineCounter:
    def __init__(self, a, b, forget_after=150):
        self.a, self.b = a, b
        self.forget_after = forget_after   # frames without sighting
        self.last = {}                     # id -> (point, frame number)
        self.colors = {}                   # id -> votes
        self.counted = set()

    def update(self, vid, point, color, frame):
        """Feed one sighting. Returns (direction, colour) on first crossing."""
        votes = self.colors.setdefault(vid, Counter())
        if color:
            votes[color] += 1
        previous = self.last.get(vid)
        self.last[vid] = (point, frame)
        if previous is None or vid in self.counted:
            return None
        if not _crossed(self.a, self.b, previous[0], point):
            return None
        self.counted.add(vid)
        direction = "down" if point[1] > previous[0][1] else "up"
        best = votes.most_common(1)[0][0] if votes else "unknown"
        return direction, best

    def cleanup(self, frame):
        """Drop vehicles that left, so memory does not grow forever."""
        old = [v for v, (_, f) in self.last.items() if frame - f > self.forget_after]
        for v in old:
            self.last.pop(v)
            self.colors.pop(v, None)
