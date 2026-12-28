"""The sentences of the daily story, in the two languages. They follow the facts of the day, so two days in a row
never read the same. Up to 90 letters each, with no catalogue number."""

from __future__ import annotations

MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
}
SIDES = {
    "en": ["north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"],
    "pt": ["o norte", "o nordeste", "o leste", "o sudeste", "o sul", "o sudoeste", "o oeste", "o noroeste"],
}
HOURS = [  # from this hour on, local time on Mars
    (0, "before dawn", "de madrugada"),
    (5, "early morning", "de manhã cedo"),
    (8, "morning", "de manhã"),
    (11, "midday", "meio-dia"),
    (14, "afternoon", "de tarde"),
    (16.5, "late afternoon", "fim de tarde"),
    (18.5, "night", "de noite"),
]


def both(en: str, pt: str) -> dict[str, str]:
    return {"en": en, "pt": pt}


def date(day: str) -> dict[str, str]:
    y, m, d = (int(x) for x in day.split("-"))
    return both(f"{d} {MONTHS['en'][m - 1]} {y}", f"{d} de {MONTHS['pt'][m - 1]} de {y}")


def hour(clock: str) -> dict[str, str]:
    h, m = (int(x) for x in clock.split(":")[:2])
    en, pt = next((e, p) for start, e, p in reversed(HOURS) if h + m / 60 >= start)
    return both(en, pt)


def side(angle: float) -> dict[str, str]:
    k = round(angle / 45) % 8
    return both(SIDES["en"][k], SIDES["pt"][k])


def number(value: float, digits: int = 0) -> dict[str, str]:
    text = f"{value:,.{digits}f}"
    return both(text, text.replace(",", " ").replace(".", ",").replace(" ", "."))


def before(n: int, year: int, wide: float) -> dict[str, str]:
    walk = round(wide / 80)  # on foot, 80 metres a minute
    return [
        both(f"{year}, from orbit: nobody had ever stood inside that ring.", f"{year}, vista da órbita: ninguém nunca tinha pisado dentro desse anel."),
        both(f"{year}: on foot, you would cross this whole photo in {walk} minutes.", f"{year}: a pé, você atravessaria esta foto inteira em {walk} minutos."),
        both(f"{year}: an empty corner of Mars. Remember where the ring is.", f"{year}: um canto vazio de Marte. Guarde bem onde está o anel."),
        both(f"{year}: from up here, nobody could tell what was inside the ring.", f"{year}: lá de cima, ninguém sabia o que havia dentro do anel."),
        both(f"{year}: only a photo from space. One day something will stop in that ring.", f"{year}: só uma foto do espaço. Um dia, algo vai parar dentro desse anel."),
    ][n % 5]


def now(n: int, f: dict) -> dict[str, str]:
    said = []
    if f["moved"] >= 20:
        d = number(f["moved"])
        said.append(both(f"The robot drove {d['en']} metres since the last story. This is the view now.", f"O robô andou {d['pt']} metros desde a última história. A vista agora é esta."))
    if f["parked"] >= 4:
        said.append(both(f"{f['parked']} days without leaving the ring. This is what the robot sees.", f"Há {f['parked']} dias o robô não sai do anel. É isto que ele vê."))
    if not f["sky"]:
        said.append(both("Inside the ring, the robot stops and looks down at these stones.", "Dentro do anel, o robô para e olha de perto para estas pedras."))
    h, s = hour(f["clock"]), side(f["side"])
    said += [
        both("Inside the ring, now: the robot looks along that beam of light.", "Dentro do anel, agora: o robô olha para onde vai aquele feixe de luz."),
        both(f"It is {h['en']} on Mars, and the robot is looking {s['en']}.", f"É {h['pt']} em Marte, e o robô olha para {s['pt']}."),
        both("From space it was only a dot. Standing there, it looks like this.", "Do espaço era só um ponto. De pé, lá dentro, é assim."),
    ]
    return said[n % len(said)]


def question(n: int, f: dict) -> dict[str, str]:
    km = number(f["km"], 1)
    asked = [
        both("If you could pick up one of these stones, which one would you take?", "Se você pudesse pegar uma dessas pedras, qual levaria?"),
        both("What do you think is behind that hill?", "O que você acha que tem atrás desse morro?") if f["sky"] else both("How long have these stones been lying there?", "Há quanto tempo essas pedras estão aí?"),
        both(f"It has already driven {km['en']} km. Where will it stop next?", f"Ele já andou {km['pt']} km. Onde vai parar da próxima vez?"),
        both("Would you go left or right from here?", "Daqui, você iria para a esquerda ou para a direita?"),
        both("Do you see anything the robot should look at up close?", "Você vê alguma coisa que o robô devia olhar de perto?"),
        both("What would you do first if you woke up here?", "O que você faria primeiro se acordasse aqui?"),
        both("What sound do you think the wind makes in this place?", "Que barulho você acha que o vento faz nesse lugar?"),
    ]
    if f["parked"] >= 7:
        asked.insert(0, both(f"{f['parked']} days in the same place. When will it leave?", f"{f['parked']} dias no mesmo lugar. Quando será que ele vai embora?"))
    return asked[n % len(asked)]


def how(f: dict) -> list[dict[str, str]]:
    old, new, wide, km = date(f["old"]), date(f["new"]), number(f["wide"]), number(f["km"], 2)
    off = number(f["off"])
    colour = f["orbit_kind"] == "COLOR"
    wide_camera = f["camera"] == "wide"
    since = (int(f["new"][:4]) - int(f["old"][:4]))
    return [
        both(
            f"Before: HiRISE, a camera that orbits Mars, took this photo on {old['en']}. It shows {wide['en']} metres of ground from side to side."
            + (" Its colours include infrared, which our eyes do not see." if colour else " It was taken in black and white.")
            + f" We drew the ring and the beam: the ring is where the official map puts the robot, and the beam is where its camera points in the third photo. The survey's position for this photo is off by {off['en']} metres here, so we fitted it to the map that guided the landing. We tested this in nine photos taken after the landing: the robot showed up within 12 metres of our ring. Count on an error of up to 30 metres.",
            f"Antes: a HiRISE, uma câmera que gira em volta de Marte, tirou esta foto em {old['pt']}. Ela mostra {wide['pt']} metros de chão, de um lado ao outro."
            + (" As cores incluem o infravermelho, que o olho não vê." if colour else " Ela foi tirada em preto e branco.")
            + f" O anel e o feixe são desenho nosso: o anel é onde o mapa oficial põe o robô, e o feixe é para onde a câmera dele aponta na terceira foto. A posição que veio com a foto erra por {off['pt']} metros aqui, então a encaixamos no mapa que guiou o pouso. Testamos isso em nove fotos tiradas depois do pouso: o robô apareceu a até 12 metros do nosso anel. Conte com um erro de até 30 metros.",
        ),
        both(
            f"After: the landing of Perseverance, on 18 February 2021, seen by the cameras of the spacecraft itself. We tell it in {f['chapters']} photos, one at a time. This is number {f['chapter']}. We adjusted the light and the colour.",
            f"Depois: o pouso do Perseverance, em 18 de fevereiro de 2021, visto pelas câmeras da própria nave. Contamos a chegada em {f['chapters']} fotos, uma de cada vez. Esta é a número {f['chapter']}. Acertamos a luz e a cor.",
        ),
        both(
            f"Now: taken on {new['en']}, at {f['clock'][:5]} by the clock of that place on Mars, by the {'navigation camera' if wide_camera else 'colour camera on the mast'}. It is a raw photo, as NASA receives it. "
            + ("We cut the edges and corrected a green tint." if wide_camera else "It arrives grey, with the colour folded inside, and we unfold it.")
            + " The colour is close, not exact. "
            + (f"A fixed rule chose it among {f['among']} photos, with no artificial intelligence: sharp, with light, and with rocks or a horizon." if f["among"] else "This one was chosen by eye."),
            f"Agora: foto de {new['pt']}, às {f['clock'][:5]} no relógio daquele lugar de Marte, feita pela {'câmera de navegação' if wide_camera else 'câmera colorida do mastro'}. É uma foto crua, como a NASA recebe. "
            + ("Cortamos as bordas e corrigimos um tom esverdeado." if wide_camera else "Ela chega cinza, com a cor dobrada dentro do arquivo, e nós a abrimos.")
            + " A cor é aproximada. "
            + (f"Uma regra fixa escolheu esta entre {f['among']} fotos, sem inteligência artificial: nítida, com luz, e com pedras ou horizonte." if f["among"] else "Esta foi escolhida a olho."),
        ),
        both(
            f"By the day of this photo the robot had driven {km['en']} km since it landed. The photo from orbit is {since} years older than the last one.",
            f"Até o dia desta foto, o robô tinha andado {km['pt']} km desde o pouso. A foto da órbita é {since} anos mais velha do que a última.",
        ),
    ]
