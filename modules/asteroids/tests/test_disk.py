"""One changed bit has to stop the measure."""

import json

import pytest

from asteroids import disk, twice


@pytest.mark.parametrize("size", [0, 1, 4095, 4096, 4097, 80640])
def test_reads_the_same_bytes(tmp_path, monkeypatch, size):
    monkeypatch.setattr(disk, "SUMS", {})
    file = tmp_path / "photo.fits"
    file.write_bytes(bytes(k * 7 % 251 for k in range(size)))
    assert disk.disk(file) == file.read_bytes()


def test_a_photo_that_changes_stops_the_run(tmp_path, monkeypatch):
    monkeypatch.setattr(disk, "SUMS", {})
    file = tmp_path / "photo.fits"
    file.write_bytes(b"\x00" * 5000)
    disk.disk(file)
    file.write_bytes(b"\x00" * 4000 + b"\x01" + b"\x00" * 999)
    with pytest.raises(RuntimeError):
        disk.disk(file)


def test_two_runs_are_compared_to_the_last_digit(tmp_path, monkeypatch):
    monkeypatch.setattr(twice, "WORK", tmp_path)
    for k, digit, total in ((0, "1", "aa"), (1, "1", "aa")):
        (tmp_path / "twice" / str(k)).mkdir(parents=True)
        (tmp_path / "twice" / str(k) / "2025-dd1-positions.csv").write_text(f"ra,dec\n10.00000{digit},5.0\n", "utf8")
        (tmp_path / "twice" / str(k) / "2025-dd1-sums.json").write_text(json.dumps({"a.fits": total}), "utf8")
    assert twice.differences("2025 DD1") == []
    (tmp_path / "twice" / "1" / "2025-dd1-positions.csv").write_text("ra,dec\n10.000002,5.0\n", "utf8")
    (tmp_path / "twice" / "1" / "2025-dd1-sums.json").write_text(json.dumps({"a.fits": "ab"}), "utf8")
    assert len(twice.differences("2025 DD1")) == 2
