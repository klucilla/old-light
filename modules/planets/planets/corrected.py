"""The archive story of HIP 41378 b: a catalog had the planet about 4 times too small, and corrected it after our notice.

    uv run python -m planets.corrected     # writes daily/archive/grew-in-a-day/

The two sizes come from the table of the hunt and from the catalog on 28 December 2026. The sky behind is asked again each time.
"""

from planets import daily
from planets.archive import ROOT

NAME, CLAIM = "HIP 41378 b", "planets-single-cells"
NOW = 0.232  # Jupiter radii, read in the catalog on 28 December 2026, at 20:44 (UTC)


def story_of(photo) -> tuple[dict, dict]:
    r = next(r for r in daily.table(ROOT / "hunts" / "01-slips.csv") if r["planet"] == NAME and r["claim"] == CLAIM)
    earths = daily.UNITS["Jupiter radii"]
    wrong, now = float(r["listed"]) * earths, NOW * earths
    say = lambda x, lang: daily.fact("size", x, 0, lang)  # noqa: E731
    phrases = [
        daily.both(lambda x: daily.pick("On 27 December 2026 a list says: {}.", "Em 27 de dezembro de 2026, uma lista diz: {}.")[x].format(say(wrong, x))),
        daily.both(lambda x: daily.pick("On the 28th, after our notice: {}.", "No dia 28, depois do nosso aviso: {}.")[x].format(say(now, x))),
        daily.pick("The planet never changed. The dashed ring is the wrong size.", "O planeta nunca mudou. O anel tracejado é o tamanho errado."),
    ]
    source = (daily.EU, "https://exoplanet.eu/catalog/hip_41378_b--3974/", daily.credits("size", daily.CREDIT[daily.EU]))
    photos = [
        daily.photo_line(when, date, phrase, daily.described("size", phrase), *source)
        for when, date, phrase in zip(("before", "after", "now"), ("2026-12-27", "2026-12-28", "2026-12-28"), phrases)
    ]
    sizes = (wrong, now)
    pictures = {
        "before": daily.draw(photo, "size", NAME, sizes, wrong),
        "after": daily.draw(photo, "size", NAME, sizes, now),
        "now": daily.draw(photo, "size", NAME, sizes, now, wrong),
    }
    how = [
        daily.pick(
            "It did not grow. The number in the list was wrong, and it was corrected. The planet is HIP 41378 b, and the list is Exoplanet.eu, a big catalog of planets of other stars.",
            "Ele não cresceu. O número da lista estava errado e foi corrigido. O planeta é o HIP 41378 b, e a lista é o Exoplanet.eu, um grande catálogo de planetas de outras estrelas.",
        ),
        daily.pick(
            f"The catalog had a radius of {r['listed']} of Jupiter. The paper, {r['paper']}, has 2.595 of the Earth, which is 0.2315 of Jupiter. "
            f"We wrote to the catalog on 27 December 2026, and on the 28th it had {NOW}. We do not know where the first number came from.",
            f"O catálogo tinha um raio de {r['listed'].replace('.', ',')} do de Júpiter. O artigo, {r['paper'].replace('et al.', 'e outros')}, tem 2,595 do da Terra, que é 0,2315 do de Júpiter. "
            f"Escrevemos ao catálogo em 27 de dezembro de 2026, e no dia 28 ele já tinha {str(NOW).replace('.', ',')}. Não sabemos de onde veio o primeiro número.",
        ),
        daily.drawn_note("size"),
        daily.pick(
            "Astronomers had already measured the right size. We only compared the list with the paper. A catalog brings together thousands of numbers, and a few slips are to be expected.",
            "Os astrônomos já tinham medido o tamanho certo. Nós só comparamos a lista com o artigo. Um catálogo junta milhares de números, e alguns enganos são de esperar.",
        ),
    ]
    question = daily.pick("How did this planet grow 4 times wider in one day?", "Como este planeta cresceu 4 vezes em um dia?")
    return {"label": "story", "idea": "wrong-numbers", "claim": CLAIM, "corrected": True, "photos": photos, "question": question, "how": how}, pictures


def main() -> None:
    daily.write(ROOT / "daily" / "archive" / "grew-in-a-day", *story_of(daily.sky(126.61667, 10.08028)))


if __name__ == "__main__":
    main()
