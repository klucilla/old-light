"""Where the list of steady stars comes from, without the internet."""
import pytest

from stars import daily, key


def text(n=key.STANDARDS, last=key.LAST):
    head = "#Name: II/183A/table2\nStar\tRAJ2000\tDEJ2000\tVmag\n \t\t\tmag\n---\t---\t---\t---\n"
    return head + "S 1\t0 0 1\t+0 0 1\t10.0\n" * (n - 1) + f"{last[0]}\t23 51 53\t+00 28 17\t{last[1]}\n"


def test_the_first_copy_with_the_whole_list_is_kept(monkeypatch, tmp_path):
    asked = []

    def get(url, timeout, tries):
        assert url.endswith(key.LANDOLT)
        url = url.removesuffix(key.LANDOLT)
        asked.append(url)
        if url == key.COPIES[0]:
            raise OSError("down")
        return {key.COPIES[1]: b"", key.COPIES[2]: text()[:4096].encode(), key.COPIES[3]: text().encode()}[url]

    monkeypatch.setattr(key, "ROOT", tmp_path)
    monkeypatch.setattr(daily, "get", get)
    assert key.standards() == text() and asked == key.COPIES
    assert key.standards() == text() and len(asked) == 4  # the second time it comes from the file


@pytest.mark.parametrize("bad", ["", "<html>", text(525), text(last=("PG2349+002", "13.27")), text().replace("II/183A/table2", "II/183A/table1")])
def test_a_list_that_is_not_whole_is_not_kept(monkeypatch, tmp_path, bad):
    monkeypatch.setattr(key, "ROOT", tmp_path)
    monkeypatch.setattr(daily, "get", lambda *a, **k: bad.encode())
    with pytest.raises(LookupError):
        key.standards()
    assert not list(tmp_path.iterdir())
