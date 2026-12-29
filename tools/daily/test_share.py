import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import share  # noqa: E402

TWO = lambda en, pt: {"en": en, "pt": pt}  # noqa: E731


class Findings(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name, grey in (("before", 40), ("after", 200)):
            Image.new("RGB", (640, 640), (grey,) * 3).save(self.root / f"{name}.webp")
        self.card = {"question": TWO("Is it there?", "Está ali?"), "before": {"file": "before.webp", "date": "2019-11-02"}, "after": {"file": "after.webp", "label": TWO("144 photos", "144 fotos")},
                     "credit": "The Zwicky Transient Facility project. " * 20, "source": "https://irsa.ipac.caltech.edu/x"}

    def test_the_date_is_the_one_of_the_page(self):
        self.assertEqual([share.day({"date": d}, "pt") for d in ("1986", "2026-12", "2019-11-02")], ["1986", "dez de 2026", "2 de nov de 2019"])
        self.assertEqual([share.day({"date": d}, "en") for d in ("1986", "2026-12", "2019-11-02")], ["1986", "Dec 2026", "Nov 2, 2019"])

    @unittest.skipUnless(share.FONTS.is_dir(), "the fonts come with `npm ci`")
    def test_before_and_after_side_by_side(self):
        pictures = share.Pictures(self.root / "out")
        self.assertEqual(pictures.finding(self.card, "finding-x", self.root, weak=True), "finding-x")
        (words, how) = pictures.jobs[self.root / "out" / "finding-x.pt.jpg"]
        self.assertIn("Zwicky Transient Facility (ZTF)", words[2])  # the whole sentence does not fit, and a name has to
        self.assertEqual((how["seals"], how["dates"]), (["candidata fraca"], ["2 de nov de 2019", "144 fotos"]))
        self.assertEqual(pictures.draw(), 2)
        with Image.open(self.root / "out" / "finding-x.pt.jpg") as im:
            self.assertEqual(im.size, (1200, 630))
            left, right = im.getpixel((share.PANEL + 150, 300)), im.getpixel((share.PANEL + 550, 300))
        self.assertLess(left[0], 60)
        self.assertGreater(right[0], 180)

    def test_no_picture_without_its_photo(self):
        (self.root / "after.webp").unlink()
        self.assertIsNone(share.Pictures(self.root / "out").finding(self.card, "finding-x", self.root))


if __name__ == "__main__":
    unittest.main()
