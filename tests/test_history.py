from history import History
from pipeline import Line


def line(i):
    return Line(en=f"en{i}", pt=f"pt{i}", ts=float(i))


def test_limit_drops_oldest():
    h = History(max_items=3)
    for i in range(5):
        h.add(line(i))
    assert [l.pt for l in h.items()] == ["pt2", "pt3", "pt4"]


def test_follow_starts_true():
    assert History(max_items=3).follow is True


def test_scrolling_up_stops_following_and_bottom_resumes():
    h = History(max_items=3)
    h.set_scroll_position(at_bottom=False)
    assert h.follow is False
    h.set_scroll_position(at_bottom=True)
    assert h.follow is True
