"""The answer key: what is already known about SN 2023ixf, with the paper each number comes from.

Hosseinzadeh et al. 2023, https://doi.org/10.3847/2041-8213/ace4c4 (section 2.1)
Hiramatsu et al. 2023, https://doi.org/10.3847/2041-8213/acf299 (section 2)
"""
from dataclasses import dataclass

RA, DEC = 210.910750, 54.311694  # degrees, J2000. 14:03:38.58 +54:18:42.1
FIRST_LIGHT = 60082.743  # MJD, give or take 0.083 days (Hiramatsu et al.)
ANNOUNCED = 60083.72726  # MJD. Start of the image by Koichi Itagaki, 19 May 2023, 17:27:15 UTC
REPORTED = "2023-05-19 21:42:21 UTC"  # when that image reached the Transient Name Server

ZTF_WITNESS = "20230519322986"  # the ZTF exposure Perley and Irani found after the announcement
ZTF_MAG, ZTF_BEFORE_LIMIT = 15.87, 21.27  # green filter: the detection, and the limit two days earlier


@dataclass(frozen=True)
class Known:
    who: str
    hours: tuple[float, float]  # before the announcement image: latest and earliest
    mag: float | None
    paper: str


HOSSEINZADEH, HIRAMATSU = "10.3847/2041-8213/ace4c4", "10.3847/2041-8213/acf299"
KNOWN = [
    Known("Chufarin et al.", (21.6, 21.6), 18.76, HIRAMATSU),
    Known("Mao et al.", (21.0, 21.0), 17.7, HOSSEINZADEH),
    Known("Hamann", (17, 20), None, HOSSEINZADEH),
    Known("Oostermeyer", (16, 20), 17.3, HOSSEINZADEH),
    Known("Limeburner", (14, 14), 15.5, HOSSEINZADEH),
    Known("Filippenko et al.", (11, 11), 16.0, HOSSEINZADEH),
    Known("ZTF (Perley and Irani)", (10, 10), 15.87, HOSSEINZADEH),
    Known("Koltenbah", (7, 12), None, HOSSEINZADEH),
    Known("Kennedy", (7, 11), 15.3, HOSSEINZADEH),
    Known("Potapov (Chufarin et al.)", (0.5, 0.5), 14.27, HOSSEINZADEH),
]
