# The sky of your city tonight: what counts as right

Written on 31 December 2026, before the calculation was compared with anything. If a line changes after that, the change is written at the end, with the reason. A case that fails is corrected in the calculation. It is never taken out, and the limits do not get wider.

## What is compared

Our numbers come from `site/src/today/heaven.ts`, which runs on the device of the person. The answer key is [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/), asked for the place of each city on the ground, not for the middle of the Earth, and without the air (`APPARENT=AIRLESS`).

- **Cities, 12:** São Paulo, Manaus, Macapá, Porto Alegre, Punta Arenas, Lisbon, New York, Tokyo, Sydney, Cape Town, Reykjavik, Tromsø. Six are south of the equator or on it. In the last one the Sun does not set in June and does not rise in December.
- **Moments, 8, UTC:** 2026-12-31 23:00, 2027-03-21 02:00, 2027-06-21 10:00, 2027-09-23 19:00, 2028-01-15 06:00, 2028-08-07 22:00, 2029-05-02 14:00, 2030-11-11 01:00.
- **Bodies, 7:** the Sun, the Moon, Mercury, Venus, Mars, Jupiter, Saturn. That is 672 places in the sky.
- **Sunrise and sunset:** the same 12 cities on 2027-03-21, 2027-06-21, 2027-09-23 and 2027-12-21.

## The limits

| What | Limit |
| --- | --- |
| Height of the Sun and of a planet | 1 degree |
| Side of the Sun and of a planet, as a distance in the sky (difference of azimuth times the cosine of the height) | 1 degree |
| Height and side of the Moon | 2 degrees |
| Brightness of a planet at 15 degrees or more from the Sun | 0.3 magnitudes |
| Sunrise and sunset: our height of the Sun at the minute that Horizons gives | within 0.3 degrees of -0.833 |
| A day without sunrise or sunset at Horizons | we also have none |

The last two are in degrees and not in minutes because near the poles the Sun goes along the horizon, and a small error in height is a big one in minutes.

## When the page may say that something can be seen

- **Dark:** the Sun is at least 6 degrees under the horizon for the Moon, Venus and Jupiter, and at least 9 for Mercury, Mars, Saturn and the stars. Never with the Sun above the horizon.
- **High enough:** at least 10 degrees above the horizon. Lower than that, houses, trees and haze hide it.
- **"The brightest point"** only when it wins, after the air dims each one by its height, by at least 0.3 magnitudes against every other planet and every star that is up. The Moon is not a point: when it is up, the sentence says so.
- **Never:** that the sky will be clear. Clouds, city lights and buildings do not enter, and the page says it.

## What "tonight" is

- The night runs from one solar noon to the next, in the city that the person chose.
- If it is already dark there, the page speaks of now. If not, it speaks of the first full hour or half hour with the Sun 12 degrees under the horizon, or of the darkest moment when it does not go that low.
- After midnight the night is still the same one, until it is no longer dark. Then the page speaks of the next one.
- If the Sun does not go 6 degrees under the horizon, the page says that the night does not get dark. If it does not set, it says that. If it does not rise, it says that too.
- The hour is the one of the city, never the one of the device.
- Without a city, the page does not guess: not from the clock, not from the language, not from the address.

## Changes

All on 31 December 2026, after the comparison with Horizons, which had nothing outside the limits. None of them touches the comparison or its limits. They are about what the page says.

- **Long enough:** a planet or the Moon enters the list of the night only when it can be seen for 20 minutes. Our own test found Jupiter "visible" for one minute before dawn in Natal.
- **The first minutes of the dark:** when the Sun is 6 to 12 degrees under the horizon and nothing can be seen yet, the page speaks of the hour when it will be dark, and not of now.
- **When no point wins:** the page names a planet that is at least 15 degrees high, and if there is none, the brightest star. A planet lower than that may go in a few minutes.
- **Already gone** is not the same as **not tonight**. The page first said "not tonight" of Saturn, in Lisbon, after it had set.
- **Dark for 24 hours:** the page counts from now to the same hour of the next day, and promises no dawn. With the noon as the end of the night, it said in Longyearbyen that Jupiter and Saturn had gone, and both were still to come.
- **A star needs a wider lead:** a planet is "the brightest point" when it wins by 0.3 magnitudes, as before. A star now has to win by 0.6. The brightness of the stars comes from SAO, an old list, and with 0.3 the page called Canopus the brightest when Alpha Centauri was.
- **Figures:** 32 that people know or that show the way. The faint ones left the list, because nobody finds them from a city.
