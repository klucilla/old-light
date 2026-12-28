"""An archive that is down is not an archive without the photo."""

import urllib.error

import pytest

from asteroids import adopt


def world(monkeypatch, answers, known=True):
    """The archive gives these answers one by one. Returns the pauses that were made."""
    pauses, left = [], list(answers)

    def opened(url):
        if url == adopt.KNOWN[0]:
            if known:
                return b"known"
            raise urllib.error.HTTPError(url, 502, "", None, None)
        a = left.pop(0)
        if isinstance(a, int):
            raise urllib.error.HTTPError(url, a, "", None, None)
        return a

    monkeypatch.setattr(adopt, "opened", opened)
    monkeypatch.setattr(adopt, "KNOWN", (adopt.KNOWN[0], adopt.hashlib.sha256(b"known").hexdigest()))
    monkeypatch.setattr(adopt.time, "sleep", lambda s: pauses.append(s / 60))
    return pauses


def test_waits_longer_each_time_then_once_an_hour(monkeypatch):
    pauses = world(monkeypatch, [502] * 9 + [b"photo"])
    assert adopt.patient("a.fits") == b"photo"
    assert pauses == [1, 2, 5, 10, 20, 30, 60, 60, 60]


def test_no_such_photo_only_while_awake(monkeypatch):
    assert world(monkeypatch, [404]) == [] and adopt.patient("a.fits") == b""
    pauses = world(monkeypatch, [404, b"photo"], known=False)
    assert adopt.patient("a.fits") == b"photo" and pauses == [1]


def test_a_wrong_question_stops(monkeypatch):
    world(monkeypatch, [400])
    with pytest.raises(urllib.error.HTTPError):
        adopt.patient("a.fits")


def test_a_page_that_says_closed_is_not_a_photo(monkeypatch):
    class Answer:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self):
            return b"<html>down</html>"

    monkeypatch.setattr(adopt.urllib.request, "urlopen", lambda *_, **__: Answer())
    with pytest.raises(ConnectionError):
        adopt.opened("a.fits?center=1")
