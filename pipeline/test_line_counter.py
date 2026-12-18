from line_counter import LineCounter


def make():
    return LineCounter((0, 100), (200, 100))


def test_counts_once_with_majority_colour():
    c = make()
    assert c.update(1, (50, 80), "red", 1) is None
    assert c.update(1, (50, 90), "red", 2) is None
    assert c.update(1, (50, 110), "blue", 3) == ("down", "red")
    assert c.update(1, (50, 90), "red", 4) is None      # jitter: not again
    assert c.update(1, (50, 110), "red", 5) is None


def test_up_and_unknown_colour():
    c = make()
    c.update(2, (50, 120), None, 1)
    assert c.update(2, (50, 80), None, 2) == ("up", "unknown")


def test_passing_beside_the_line_is_ignored():
    c = make()
    c.update(3, (300, 80), "red", 1)
    assert c.update(3, (300, 120), "red", 2) is None


def test_stopping_on_the_line_counts():
    c = make()
    c.update(4, (50, 90), "red", 1)
    assert c.update(4, (50, 100), "red", 2) == ("down", "red")
