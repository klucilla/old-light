"""The stories kept for days without news, in daily/archive/. Sixteen worlds that a spacecraft or a radar has already seen from close by.

    uv run --locked python -X utf8 -m asteroids.shelf --day 2026-12-28            # all of them
    uv run --locked python -X utf8 -m asteroids.shelf --day 2026-12-28 vesta ida

`day` is the day of the drawing "now". All of them were known before September 2018, so none can be in the queue of "Adopt an asteroid":
`ours`, in daily.py, checks each one. The facts are in the captions of NASA's Photojournal, linked in each story, and in JPL's Small-Body Database.
"""

import argparse
import datetime as dt
import io
import json
import math

from PIL import Image

from . import daily, drawings
from .daily import far, get, long_day, month, two

ARCHIVE = daily.HERE / "daily" / "archive"
SBDB, NASA = "https://ssd-api.jpl.nasa.gov/sbdb.api", "https://images-api.nasa.gov/asset/"
PLUTO = "999"
DAWN, RADAR = "NASA/JPL-Caltech/UCLA/MPS/DLR/IDA", "NASA/JPL-Caltech/GSSR"

# who: how the rock is called in "How do we know". seen: the day somebody noticed it. photo: the day of the picture from close by.
# about: where the subject is in the picture, in pixels. cell: the piece to use, when many pictures come in one.
STORIES = {
    "ceres": dict(
        idea="first-look", sbdb="1", seen="1801-01-01", nasa="PIA21079", about=(335, 45, 955, 800), credit=DAWN, photo="2015",
        after=("Up close in 2015: a round world, all on its own, full of craters.", "De perto, em 2015: um mundo redondo, inteiro, cheio de crateras."),
        alt=("A round grey-brown world, half in shadow, covered with small craters.", "Um mundo redondo, marrom acinzentado, meio na sombra, coberto de pequenas crateras."),
        question=("For two centuries it was only a dot. What do other dots hide?", "Por dois séculos foi só um ponto. O que os outros pontos escondem?"),
        who=("The dot is Ceres. Giuseppe Piazzi noticed it on 1 January 1801. It is about 940 km wide, and today it is called a dwarf planet.",
             "O ponto é Ceres. Giuseppe Piazzi o notou em 1º de janeiro de 1801. Ele tem uns 940 km de largura, e hoje é chamado de planeta anão."),
        close=("The second picture was made with photos that the Dawn spacecraft took in 2015. The colours are close to what the eye would see.",
               "A segunda imagem foi feita com fotos que a sonda Dawn tirou em 2015. As cores são próximas das que o olho veria."),
    ),
    "vesta": dict(
        idea="looks-like", sbdb="4", seen="1807-03-29", nasa="PIA15678", about=(70, 140, 630, 590), credit=DAWN, photo="2012",
        after=("Up close at last. Three of its craters together look like a snowman.", "Enfim de perto. Três crateras juntas parecem um boneco de neve."),
        alt=("A grey, slightly flattened world, with three round craters in a row at the top left.", "Um mundo cinza, um pouco achatado, com três crateras redondas em fila no alto, à esquerda."),
        question=("Can you find the snowman?", "Você consegue achar o boneco de neve?"),
        who=("The dot is Vesta. Heinrich Olbers noticed it on 29 March 1807. It is about 520 km wide.", "O ponto é Vesta. Heinrich Olbers o notou em 29 de março de 1807. Ele tem uns 520 km de largura."),
        close=("The second picture joins some of the best photos of the Dawn spacecraft, which studied Vesta from July 2011 to September 2012. At the bottom there is a mountain more than twice as high as Everest.",
               "A segunda imagem junta algumas das melhores fotos da sonda Dawn, que estudou Vesta de julho de 2011 a setembro de 2012. Embaixo há uma montanha com mais de duas vezes a altura do Everest."),
    ),
    "eros": dict(
        idea="looks-like", sbdb="433", seen="1898-08-13", nasa="PIA02467", about=(155, 60, 880, 625), credit="NASA/JPL/JHUAPL", photo="2000-02-14",
        after=("Up close in 2000: a potato 34 km long, with a big hole in the middle.", "De perto, em 2000: uma batata de 34 km, com um buraco grande no meio."),
        alt=("A long grey rock lying across the picture, with a large crater in the middle.", "Uma pedra cinza e comprida atravessada na imagem, com uma cratera grande no meio."),
        question=("Is this a potato or a rock in the sky?", "Isto é uma batata ou uma pedra do céu?"),
        who=("The dot is the asteroid Eros. Gustav Witt noticed it on 13 August 1898. It is about 34 km long and 11 km wide.", "O ponto é o asteroide Eros. Gustav Witt o notou em 13 de agosto de 1898. Ele tem uns 34 km de comprimento e 11 km de largura."),
        close=("The second picture joins four photos taken by the NEAR spacecraft on 14 February 2000, just after it entered orbit. It was the first picture of an asteroid taken from orbit around it. The big crater is 6 km wide.",
               "A segunda imagem junta quatro fotos da sonda NEAR, de 14 de fevereiro de 2000, logo depois de entrar em órbita. Foi a primeira imagem de um asteroide feita em órbita dele. A cratera grande tem 6 km."),
    ),
    "ida": dict(
        idea="moon-of-a-rock", sbdb="243", seen="1884-09-29", nasa="PIA00069", about=(175, 165, 730, 480), credit="NASA/JPL", photo="1993-08-28",
        after=("Up close in 1993, a surprise: the rock has a tiny moon. It is on the right.", "De perto, em 1993, uma surpresa: a pedra tem uma luazinha. Ela está à direita."),
        alt=("A long rock full of craters. To its right, apart from it, there is a small dot of light.", "Uma pedra comprida cheia de crateras. À direita, separado dela, há um pontinho de luz."),
        question=("How many rocks up there have a moon of their own?", "Quantas pedras lá em cima têm uma lua só delas?"),
        who=("The dot is the asteroid Ida. Johann Palisa noticed it on 29 September 1884. It is about 60 km long.", "O ponto é o asteroide Ida. Johann Palisa o notou em 29 de setembro de 1884. Ele tem uns 60 km de comprimento."),
        close=("The Galileo spacecraft took the photos of the second picture on 28 August 1993, from about 10,500 km away. The small dot is Dactyl, the first moon of an asteroid ever confirmed. The colours are stronger than the eye would see.",
               "A sonda Galileo tirou as fotos da segunda imagem em 28 de agosto de 1993, a uns 10.500 km de distância. O pontinho é Dactyl, a primeira lua de um asteroide confirmada. As cores estão mais fortes do que o olho veria."),
    ),
    "gaspra": dict(
        idea="hit", sbdb="951", seen="1916-07-30", nasa="PIA00118", about=(265, 245, 825, 780), credit="NASA/JPL", photo="1991-10-29",
        after=("Up close in 1991: a rock 18 km long, worn by hits of every size.", "De perto, em 1991: uma pedra de 18 km, marcada por batidas de todo tamanho."),
        alt=("A grey rock with sharp edges and many small craters.", "Uma pedra cinza de bordas agudas, com muitas crateras pequenas."),
        question=("What hit it so many times?", "O que bateu nela tantas vezes?"),
        who=("The dot is the asteroid Gaspra. Grigory Neujmin noticed it on 30 July 1916. It is about 18 km long.", "O ponto é o asteroide Gaspra. Grigory Neujmin o notou em 30 de julho de 1916. Ele tem uns 18 km de comprimento."),
        close=("The second picture joins two photos taken by the Galileo spacecraft on 29 October 1991, from 5,300 km away, about 10 minutes before it passed closest.",
               "A segunda imagem junta duas fotos da sonda Galileo, de 29 de outubro de 1991, a 5.300 km de distância, uns 10 minutos antes do ponto mais próximo."),
    ),
    "mathilde": dict(
        idea="hit", sbdb="253", seen="1885-11-12", nasa="PIA02477", about=(180, 90, 445, 310), credit="NASA/JPL/JHUAPL", photo="1997-06-27",
        after=("Up close in 1997: the dark bite is a hole more than 10 km deep.", "De perto, em 1997: a mordida escura é um buraco com mais de 10 km de fundo."),
        alt=("A grey rock lit from the upper right. A deep shadow takes a large bite out of it.", "Uma pedra cinza iluminada do alto, à direita. Uma sombra funda tira um grande pedaço dela."),
        question=("How did it take such a hit and not break?", "Como ela levou uma batida dessas e não quebrou?"),
        who=("The dot is the asteroid Mathilde. Johann Palisa noticed it on 12 November 1885. It is about 53 km wide, and it takes more than 17 days to turn once.",
             "O ponto é o asteroide Mathilde. Johann Palisa o notou em 12 de novembro de 1885. Ele tem uns 53 km de largura e leva mais de 17 dias para dar uma volta em si mesmo."),
        close=("The second picture joins four photos taken by the NEAR spacecraft on 27 June 1997, from 2,400 km away. The depth of the crater in shadow is an estimate.",
               "A segunda imagem junta quatro fotos da sonda NEAR, de 27 de junho de 1997, a 2.400 km de distância. A profundidade da cratera na sombra é uma estimativa."),
    ),
    "pluto": dict(
        idea="looks-like", sbdb="134340", horizons=PLUTO, seen="1930-01-23", nasa="PIA20291", about=(200, 170, 835, 805), photo="2015-07-13",
        credit="NASA/Johns Hopkins University Applied Physics Laboratory/Southwest Research Institute",
        after=("Up close in 2015: a round world with a pale heart.", "De perto, em 2015: um mundo redondo com um coração claro."),
        alt=("A round, tan world with a large pale patch in the shape of a heart.", "Um mundo redondo, bege, com uma grande mancha clara em forma de coração."),
        question=("Did you expect to find a heart so far away?", "Você esperava achar um coração tão longe?"),
        who=("The dot is Pluto. Clyde Tombaugh found it in photos, and the first is of 23 January 1930. Today it is a dwarf planet, and it has a number in the list of asteroids too: 134340.",
             "O ponto é Plutão. Clyde Tombaugh o achou em fotos, e a primeira é de 23 de janeiro de 1930. Hoje ele é um planeta anão, e também tem um número na lista dos asteroides: 134340."),
        close=("The New Horizons spacecraft took the second photo on 13 July 2015, from 768,000 km away. The colour comes from another camera, with less detail.",
               "A sonda New Horizons tirou a segunda foto em 13 de julho de 2015, a 768 mil km de distância. A cor vem de outra câmera, com menos detalhe."),
    ),
    "diary": dict(
        idea="first-look", sbdb="5535", seen="1942-03-23", nasa="PIA02885", about=(80, 105, 358, 288), credit="NASA/JPL-Caltech", photo="2002-11-02",
        after=("Up close in 2002: a rock almost 7 km long, named after a girl who kept a diary.", "De perto, em 2002: uma pedra de quase 7 km. O nome é de uma menina com um diário."),
        alt=("A pale, blurred rock with an irregular outline, on black.", "Uma pedra clara e borrada, de contorno irregular, no preto."),
        question=("Which girl gave her name to this rock?", "Que menina deu nome a esta pedra?"),
        who=("The dot is the asteroid Annefrank. Karl Reinmuth noticed it on 23 March 1942. The name honours Anne Frank.", "O ponto é o asteroide Annefrank. Karl Reinmuth o notou em 23 de março de 1942. O nome é uma homenagem a Anne Frank."),
        close=("The Stardust spacecraft took the second photo on 2 November 2002, on its way to a comet, from about 3,300 km away. The straight edge on the right may come from the processing of the photo.",
               "A sonda Stardust tirou a segunda foto em 2 de novembro de 2002, a caminho de um cometa, a uns 3.300 km de distância. A borda reta à direita pode ser efeito do tratamento da foto."),
    ),
    "toutatis": dict(
        idea="how-it-turns", sbdb="4179", seen="1989-01-04", nasa="PIA16599", about=(241, 87, 640, 545), credit="NASA/JPL-Caltech", photo="2012-12",
        after=("In 2012 a radar saw it pass: a long rock that tumbles as it goes.", "Em 2012, um radar a viu passar: uma pedra comprida que anda cambaleando."),
        alt=("A grainy grey picture of a long rock with two lumps, bright along its edge.", "Uma imagem cinza e granulada de uma pedra comprida com dois calombos, brilhante na borda."),
        question=("How do you count the days on a rock that tumbles?", "Como se contam os dias numa pedra que cambaleia?"),
        who=("The dot is the asteroid Toutatis. Christian Pollas noticed it on 4 January 1989.", "O ponto é o asteroide Toutatis. Christian Pollas o notou em 4 de janeiro de 1989."),
        close=("The second picture is not a photo. NASA's antenna at Goldstone sent radio waves on 12 and 13 December 2012 and listened to the echo, from about 7 million km. The rock turns around its long axis every 5.4 days and wobbles every 7.4 days, like a badly thrown ball.",
               "A segunda imagem não é uma foto. A antena da NASA em Goldstone mandou ondas de rádio em 12 e 13 de dezembro de 2012 e ouviu o eco, a uns 7 milhões de km. A pedra gira no eixo comprido a cada 5,4 dias e balança a cada 7,4, como uma bola mal jogada."),
    ),
    "peanut": dict(
        idea="looks-like", sbdb="2014 JO25", seen="2014-05-05", nasa="PIA21594", about=(1235, 625, 1467, 875), cell=(1203, 603, 1497, 897), credit=RADAR, photo="2017-04",
        after=("In 2017 a radar saw it pass: two lumps stuck together, like a peanut.", "Em 2017, um radar a viu passar: dois calombos grudados, como um amendoim."),
        alt=("A grey radar picture of a rock with two rounded lumps joined together.", "Uma imagem cinza de radar de uma pedra com dois calombos arredondados, unidos."),
        question=("Two rocks that met, or one that almost broke?", "Duas pedras que se encontraram, ou uma que quase quebrou?"),
        who=("The dot is the asteroid 2014 JO25. A survey at Mount Lemmon, in the United States, noticed it on 5 May 2014.", "O ponto é o asteroide 2014 JO25. Uma busca em Mount Lemmon, nos Estados Unidos, o notou em 5 de maio de 2014."),
        close=("The second picture is not a photo. NASA's antenna at Goldstone sent radio waves and listened to the echo. It is one of 30 pictures published in April 2017.",
               "A segunda imagem não é uma foto. A antena da NASA em Goldstone mandou ondas de rádio e ouviu o eco. É uma das 30 imagens publicadas em abril de 2017."),
    ),
    "slow-day": dict(
        idea="how-it-turns", sbdb="2007 PA8", seen="2007-08-09", nasa="PIA16474", about=(1561, 270, 1868, 540), cell=(1480, 262, 1940, 550), credit="NASA/JPL-Caltech", photo="2012-11-05",
        after=("In 2012 a radar saw it pass. One day on this rock lasts four of ours.", "Em 2012, um radar a viu passar. Um dia nesta pedra dura quatro dos nossos."),
        alt=("A grey radar picture of a rounded rock, bright on top and dark below.", "Uma imagem cinza de radar de uma pedra arredondada, clara em cima e escura embaixo."),
        question=("How long is a day on this rock?", "Quanto tempo dura um dia nesta pedra?"),
        who=("The dot is the asteroid 2007 PA8. The LINEAR survey, in the United States, noticed it on 9 August 2007. It is about 1.6 km wide and turns once every 102 hours.",
             "O ponto é o asteroide 2007 PA8. A busca LINEAR, nos Estados Unidos, o notou em 9 de agosto de 2007. Ele tem uns 1,6 km de largura e dá uma volta a cada 102 horas."),
        close=("The second picture is not a photo. NASA's antenna at Goldstone sent radio waves and listened to the echo. That day, 5 November 2012, the rock passed 6.5 million km from us.",
               "A segunda imagem não é uma foto. A antena da NASA em Goldstone mandou ondas de rádio e ouviu o eco. Naquele dia, 5 de novembro de 2012, a pedra passou a 6,5 milhões de km de nós."),
    ),
    "halloween": dict(
        idea="looks-like", sbdb="2015 TB145", seen="2015-10-10", nasa="PIA20043", about=(100, 100, 455, 500), cell=(8, 8, 514, 580), credit="NASA/JPL-Caltech/GSSR/NRAO/GB", photo="2015-10-31",
        after=("Halloween, 2015: a radar saw this rock pass by the Earth.", "Dia das Bruxas de 2015: um radar viu esta pedra passar perto da Terra."),
        alt=("A grey radar picture of a round rock with dark hollows, a little like a skull.", "Uma imagem cinza de radar de uma pedra redonda com covas escuras, um pouco como uma caveira."),
        question=("Do you see a face in it too?", "Você também vê um rosto nela?"),
        who=("The dot is the asteroid 2015 TB145. The oldest observation in its orbit is of 10 October 2015, three weeks before it passed.",
             "O ponto é o asteroide 2015 TB145. A observação mais antiga na órbita dele é de 10 de outubro de 2015, três semanas antes de ele passar."),
        close=("The second picture is not a photo. On 31 October 2015 an antenna in California sent radio waves, and a radio telescope in West Virginia listened to the echo. The rock passed safely, 480,000 km away, a little farther than the Moon.",
               "A segunda imagem não é uma foto. Em 31 de outubro de 2015, uma antena na Califórnia mandou ondas de rádio, e um radiotelescópio na Virgínia Ocidental ouviu o eco. A pedra passou sem perigo, a 480 mil km, um pouco mais longe que a Lua."),
    ),
    "corners": dict(
        idea="first-look", sbdb="2017 BQ6", seen="2017-01-26", nasa="PIA21452", about=(1236, 605, 1466, 865), cell=(1157, 594, 1530, 876), credit=RADAR, photo="2017-02-07",
        after=("In 2017 a radar saw it pass: a rock 200 metres wide, all corners.", "Em 2017, um radar a viu passar: uma pedra de 200 metros, cheia de quinas."),
        alt=("A grey radar picture of a rock with straight edges and sharp corners.", "Uma imagem cinza de radar de uma pedra com lados retos e quinas."),
        question=("Most of these rocks are rounded. Why is this one not?", "Muitas dessas pedras são arredondadas. Por que esta não é?"),
        who=("The dot is the asteroid 2017 BQ6. The oldest observation in its orbit is of 26 January 2017, less than two weeks before the radar picture.",
             "O ponto é o asteroide 2017 BQ6. A observação mais antiga na órbita dele é de 26 de janeiro de 2017, menos de duas semanas antes da imagem de radar."),
        close=("The second picture is not a photo. NASA's antenna at Goldstone sent radio waves on 7 February 2017 and listened to the echo. The rock turns once every three hours, more or less.",
               "A segunda imagem não é uma foto. A antena da NASA em Goldstone mandou ondas de rádio em 7 de fevereiro de 2017 e ouviu o eco. A pedra dá uma volta a cada três horas, mais ou menos."),
    ),
    "rock-with-moon": dict(
        idea="moon-of-a-rock", sbdb="1998 QE2", seen="1998-08-19", nasa="PIA17235", about=(690, 270, 1295, 760), credit=RADAR, photo="2013-06-01",
        after=("In 2013 a radar saw it pass. The bright dot on top is its moon.", "Em 2013, um radar a viu passar. O ponto claro em cima é a lua dela."),
        alt=("A grey radar picture: the faint curved edge of a large round rock, with a small bright dot above it.", "Uma imagem cinza de radar: a borda curva e fraca de uma grande pedra redonda, com um ponto claro acima dela."),
        question=("What is that little bright dot next to the rock?", "O que é o pontinho claro ao lado da pedra?"),
        who=("The dot is the asteroid 1998 QE2. The LINEAR survey, in the United States, noticed it on 19 August 1998. It is about 3 km wide.",
             "O ponto é o asteroide 1998 QE2. A busca LINEAR, nos Estados Unidos, o notou em 19 de agosto de 1998. Ele tem uns 3 km de largura."),
        close=("The second picture is not a photo. NASA's antenna at Goldstone sent radio waves on 1 June 2013 and listened to the echo, from 6 million km. The moon is about 600 metres wide and goes around the rock in about 32 hours.",
               "A segunda imagem não é uma foto. A antena da NASA em Goldstone mandou ondas de rádio em 1º de junho de 2013 e ouviu o eco, a 6 milhões de km. A lua tem uns 600 metros e dá a volta na pedra em cerca de 32 horas."),
    ),
    "dog-bone": dict(
        idea="looks-like", sbdb="216", seen="1880-04-10", nasa="PIA02454", about=(334, 20, 484, 100), cell=(330, 10, 490, 110), credit="NASA/JPL", photo="2000-05", drawn=True,
        after=("In 2000, radio echoes showed its shape: a dog bone more than 200 km long.", "Em 2000, ecos de rádio mostraram a forma dela: um osso de cachorro de mais de 200 km."),
        alt=("A computer model of a grey rock, thin in the middle and thick at both ends, like a bone.", "Um modelo de computador de uma pedra cinza, fina no meio e grossa nas pontas, como um osso."),
        question=("Who left a bone up there?", "Quem deixou um osso lá em cima?"),
        who=("The dot is the asteroid Kleopatra. Johann Palisa noticed it on 10 April 1880.", "O ponto é o asteroide Kleopatra. Johann Palisa o notou em 10 de abril de 1880."),
        close=("The second picture is a computer model, published in May 2000. The Arecibo telescope sent radio waves from 171 million km away, and the echoes gave the shape. It can be wrong by about 15 km.",
               "A segunda imagem é um modelo de computador, publicado em maio de 2000. O telescópio de Arecibo mandou ondas de rádio, a 171 milhões de km, e os ecos deram a forma. Ela pode errar em uns 15 km."),
    ),
    "fast-spin": dict(
        idea="how-it-turns", sbdb="2011 UW158", seen="2011-10-25", nasa="PIA19644", about=(145, 200, 430, 440), credit="NASA/JPL-Caltech/NRAO", photo="2015-07",
        after=("In 2015 a radar saw it pass. It spins once every 37 minutes.", "Em 2015, um radar a viu passar. Ela dá uma volta a cada 37 minutos."),
        alt=("A grainy radar picture of a long rock with bright straight lines along it.", "Uma imagem granulada de radar de uma pedra comprida, com linhas claras e retas ao longo dela."),
        question=("How does it spin so fast and not fall apart?", "Como ela gira tão rápido e não se desmancha?"),
        who=("The dot is the asteroid 2011 UW158. The Pan-STARRS telescope noticed it on 25 October 2011. It turns once in less than 37 minutes.",
             "O ponto é o asteroide 2011 UW158. O telescópio Pan-STARRS o notou em 25 de outubro de 2011. Ele dá uma volta em menos de 37 minutos."),
        close=("The second picture is not a photo. An antenna in California sent radio waves, and a radio telescope in West Virginia listened to the echo. The rock passed 2.4 million km from us on 19 July 2015.",
               "A segunda imagem não é uma foto. Uma antena na Califórnia mandou ondas de rádio, e um radiotelescópio na Virgínia Ocidental ouviu o eco. A pedra passou a 2,4 milhões de km de nós em 19 de julho de 2015."),
    ),
}  # fmt: skip


def close_photo(name: str) -> Image.Image:
    files = [x["href"] for x in json.loads(get(NASA + name, {}))["collection"]["items"]]
    files = [x for x in files if x.lower().endswith(".jpg")]
    best = next(x for size in ("~large", "~orig", "~medium") for x in files if size in x)
    return Image.open(io.BytesIO(get(best.replace("http://", "https://"), {})))


def make(name: str, day: dt.date) -> None:
    s = STORIES[name]
    d = json.loads(get(SBDB, {"sstr": s["sbdb"]}))
    row = {e["name"]: e["value"] for e in d["orbit"]["elements"]} | {"pdes": name}
    if not daily.ours(d["object"]["des"], d["orbit"]["first_obs"], daily.queue_names()):
        raise ValueError(f"{name} could be in the queue of the visitors")
    body, seen = s.get("horizons") or f"DES={d['object']['spkid']};", dt.date.fromisoformat(s["seen"])
    there = daily.horizons(body, daily.moments(daily.julian(seen), daily.julian(day)))
    ra, dec, now = there[0][1], there[0][2], there[1]
    pixels, plate_day = daily.old_plate(ra, dec, 0.5)
    if f"{plate_day}" >= s["photo"]:
        raise ValueError(f"{name}: the plate is of {plate_day}, after the second picture")
    then = daily.horizons(body, daily.moments(daily.julian(plate_day)))[0]
    away = daily.apart(then[1], then[2], ra, dec)
    error = 0 if body == PLUTO else then[7] / 3600  # Horizons gives no error for Pluto, whose place comes with the ones of the planets
    if math.isnan(error) or away - error < 2:
        raise ValueError(f"{name} may be in the plate")

    old, today, close, sun = month(plate_day), long_day(day), far(now[6]), far(now[5])
    second = {"when": "after", "file": "after.webp", "date": s["photo"], "phrase": two(*s["after"]), "alt": two(*s["alt"]),
              "source": {"name": f"NASA Photojournal, {s['nasa']}", "url": f"https://photojournal.jpl.nasa.gov/catalog/{s['nasa']}", "credit": s["credit"]}}  # fmt: skip
    if s.get("drawn"):
        second["drawn"] = True
    story = {
        "label": "story",
        "idea": s["idea"],
        "photos": [
            {"when": "before", "file": "before.webp", "date": f"{plate_day:%Y-%m}",
             "phrase": two(f"In {seen.year} a new dot went by here. This photo of the place is from {plate_day.year}.", f"Em {seen.year}, um ponto novo passou por aqui. Esta foto do lugar é de {plate_day.year}."),
             "alt": two("An old glass plate, with the stars in black on white and a ring in the middle.", "Uma chapa de vidro antiga, com as estrelas em preto sobre branco e um anel no meio."),
             "source": {"name": "Digitized Sky Survey", "url": "https://archive.stsci.edu/dss/", "credit": daily.DSS}},
            second,
            {"when": "now", "file": "now.webp", "date": f"{day}", "drawn": True,
             "phrase": two(f"On {today[0]} it was {close[0]} from us, the blue dot.", f"Em {today[1]}, estava a {close[1]} de nós, o ponto azul."),
             "alt": two("The Sun in the middle, with the paths of the planets around it. A blue dot is the Earth, and an orange dot is on a path of its own.",
                        "O Sol no meio, com os caminhos dos planetas em volta. Um ponto azul é a Terra, e um ponto laranja está no caminho dele."),
             "source": {"name": "NASA/JPL Horizons", "url": "https://ssd.jpl.nasa.gov/horizons/", "credit": daily.jpl(day, "Horizons System")}},
        ],
        "question": two(*s["question"]),
        "how": [
            two(*s["who"]),
            two(f"The first photo is a glass plate of {old[0]}. The ring is drawn by us: it is where the orbit of NASA/JPL puts the dot on {long_day(seen)[0]}. "
                f"When the plate was taken it was about {away:.0f} degrees away from there, so it is not in this photo.",
                f"A primeira foto é uma chapa de vidro de {old[1]}. O anel é desenho nosso: é onde a órbita da NASA/JPL põe o ponto em {long_day(seen)[1]}. "
                f"Quando a chapa foi feita, ele estava a uns {away:.0f} graus dali, então não está nesta foto."),
            two(*s["close"]),
            two(f"The last picture is a drawing of the Solar System on {today[0]}. The paths are to scale, and the Sun, the Earth and the orange dot are not. On that day it was {close[0]} from the Earth and {sun[0]} from the Sun, by NASA/JPL Horizons.",
                f"A última imagem é um desenho do Sistema Solar em {today[1]}. Os caminhos estão em escala, e o Sol, a Terra e o ponto laranja não. Nesse dia ele estava a {close[1]} da Terra e a {sun[1]} do Sol, pelo Horizons, da NASA/JPL."),
        ],
    }  # fmt: skip
    out = ARCHIVE / name
    out.mkdir(parents=True, exist_ok=True)
    pictures = {
        "before": drawings.ring(drawings.plate(pixels), drawings.W / 2, drawings.H / 2, 46),
        "after": drawings.portrait(close_photo(s["nasa"]), s["about"], s.get("cell")),
        "now": daily.solar_system(row, now, day),
    }
    for file, picture in pictures.items():
        (out / f"{file}.webp").write_bytes(drawings.webp(picture))
    (out / "story.json").write_text(json.dumps(story, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
    print(f"{name}: plate of {plate_day}, {away:.0f} degrees away, now {now[6]:.2f} au", flush=True)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--day", type=dt.date.fromisoformat, required=True)
    p.add_argument("names", nargs="*", default=list(STORIES))
    a = p.parse_args()
    for name in a.names or STORIES:
        try:
            make(name, a.day)
        except (daily.Nothing, *daily.TROUBLE) as e:
            print(f"{name}: {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    main()
