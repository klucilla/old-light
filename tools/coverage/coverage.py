"""What each project looks at, what it does not look at, why, and how much is left. Order of the owner, 30 December 2026.

    python tools/coverage/coverage.py            writes docs/coverage.md again
    python tools/coverage/coverage.py --check    stops with 1 when the page is old

Every number on the page comes from a table of a hunt, so nobody types one. The words are here. It is in Portuguese because the owner reads it.
The sources of each project are in modules/<name>/hunts/sources.csv: source, state (used, missing, or tried when it was tested and did not serve), since (the day it was turned on, empty for the ones of the beginning) and why.
Only the session of the project changes that table, in the pull request that turns a source on or gives up on it.
The page only knows what is in the repository. What changes every day is in the branch `daily`, and `line` puts it in the notice of Monday.
"""
import argparse
import csv
import gzip
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "coverage.md"
NAMES = {"planets": "Planetas", "witness": "Testemunha", "stars": "Estrelas", "asteroids": "Asteroides", "worlds": "Mundos"}
MOON = 37.9e6  # square kilometers, the whole surface
BELT = 41348  # asteroids of the main belt in the list of modules/asteroids/hunts/adopt-queue.md


def rows(path: str, root: Path = ROOT) -> list[dict]:
    raw = (root / "modules" / path).read_bytes()
    return list(csv.DictReader(io.StringIO((gzip.decompress(raw) if path.endswith(".gz") else raw).decode("utf8"))))


def n(x: float) -> str:
    return f"{round(x):,}".replace(",", ".")


def many(x: int, one: str, more: str) -> str:
    return f"{n(x)} {one if x == 1 else more}"


def searched(project: str, root: Path = ROOT) -> int:
    """The number of the scoreboard of its page."""
    return json.loads((root / f"site/src/scenes/{project}/content.json").read_text("utf8"))["hunt"]["searched"]


# ---------------------------------------------------------------- one function for each project: what it looks at, what is left in a few words, and what it does not look at

def planets(root: Path) -> dict:
    papers = [r for r in rows("planets/hunts/03-papers.csv.gz", root) if r["status"] != "not a paper"]
    dark = sum(r["status"] == "not checked" for r in papers)
    unread = sum(r["result"] == "not read" for r in rows("planets/hunts/03-notices.csv", root))
    numbers = sum(r["read"] == "numbers" for r in rows("planets/hunts/01-sources-rest.csv", root))
    return {
        "looks": ["As tabelas da NASA, do Exoplanet.eu e do Open Exoplanet Catalogue, procurando números que não combinam entre si",
                  "Todo dia, só as linhas novas ou alteradas desses três catálogos",
                  "Os artigos que a NASA cita, procurando errata que o catálogo não viu"],
        "done": f"{n(searched('planets', root))} planetas e {n(len(papers) - dark)} artigos",
        "left": f"{n(dark)} artigos sem saber se têm errata",
        "not": [("Artigos que não deu para conferir", "São de lugares sem busca por revista, volume e página, como o arXiv", f"{n(dark)} de {n(len(papers))}"),
                ("Erratas achadas e não lidas", "O site da revista estava fora do ar ou o texto é fechado", n(unread)),
                ("Casos resolvidos só com os números", "Ninguém abriu o artigo. Um sorteio de 30 não achou erro escondido, e isso ainda permite até 11,6%", n(numbers)),
                ("Artigos que só os outros dois catálogos usam", "A lista de artigos vem da NASA", "não contado"),
                ("Número antigo que ficou depois de uma errata", "A busca diária não abre o artigo. Só a caçada das erratas vê isso", "não se conta"),
                ("Planeta sem massa ou sem tamanho", "Não há com o que comparar", "não contado")]}


def witness(root: Path) -> dict:
    list_ = json.loads((root / "modules/witness/hunts/bright-supernovas.json").read_text("utf8"))
    films = rows("witness/hunts/tess-films-results.csv", root)
    none = sum(r["verdict"] == "no photo" for f in ("nearby-supernovas-results.csv", "nearby-supernovas-2-results.csv") for r in rows(f"witness/hunts/{f}", root))
    return {
        "looks": ["As fotos do telescópio ZTF, nos dias antes do primeiro registro de cada estrela que explodiu",
                  "Todo dia, a noite do ZTF que se abriu ao público, e a fila do que ficou para trás",
                  "Os filmes do satélite TESS, em uma caçada só"],
        "done": f"{n(searched('witness', root))} explosões",
        "left": f"{n(list_['never_looked'])} supernovas que passam na lista e nunca foram olhadas",
        "not": [("Supernovas da mesma lista", f"Cada uma leva minutos. A caçada que começou em 30/12/2026 é das {n(list_['this_hunt'])} mais brilhantes", n(list_["never_looked"])),
                ("Supernovas que saíram antes das fotos", "Pela página do TNS, o ZTF foi o primeiro a ver, ou a data não serve para a pergunta", n(list_["left_at_the_tns_step"])),
                ("Supernovas já procuradas, sem nenhuma foto boa no período", "O ZTF não passou por ali, muitas vezes porque o Sol estava perto", n(none)),
                ("Filmes do TESS cegos", "A luz espalhada da Terra e da Lua cobre a estrela", f"{n(sum(r['searched'] == 'blind' for r in films))} de {n(len(films))}"),
                ("O céu do sul, abaixo de 28 graus", "O ZTF fica na Califórnia e não vê", "não contado"),
                ("Fotos de amadores", "O AstroBin não faz buscas para outros projetos, e cada foto tem dono", "não se conta"),
                ("Estrelas fracas, perto do limite da foto", "O corte é alto de propósito, porque ninguém está olhando", "não se conta")]}


def stars(root: Path) -> dict:
    table = rows("stars/hunts/2026-12-500-stars/table.csv", root)
    blind = sum(r["verdict"] == "not tested" for k in ("3", "10", "30") for r in rows(f"stars/hunts/2026-12-before-discovery/verdicts-{k}.csv", root)) - 1  # hunt 4 tested SN 1917A
    return {
        "looks": ["As chapas de vidro de Harvard, do fim do século 19 até 1989, atrás de estrelas que explodiram ou sumiram",
                  "Todo dia, as estrelas que mudaram nesta semana nos avisos do ZTF e não estão em lista nenhuma de variáveis"],
        "done": f"{n(searched('stars', root))} estrelas",
        "left": "as estrelas fora do sorteio, que ninguém contou",
        "not": [("Estrelas fora do sorteio de 500", "A caçada começou pelos tipos que mais explodem ou somem", "não contado"),
                ("Estrelas do sorteio que não valeram", "Par errado, sem curva nas chapas, ou já vistas antes da regra", n(sum(r["searched"] != "1" for r in table))),
                ("Supernovas antigas que não deu para testar", "As chapas da época não mostram estrelas tão fracas, ou não se comparam", f"{n(blind)} de 75"),
                ("Lugares cheios de estrelas", "Na chapa uma imagem encosta na outra. É cerca de metade, e quase toda a Via Láctea", "não contado"),
                ("De 1989 a 2014", "As chapas de Harvard acabam, e o satélite Gaia ainda não tinha começado", "25 anos"),
                ("O extremo sul do céu", "A lista do dia vem do ZTF, que fica na Califórnia", "não contado")]}


def asteroids(root: Path) -> dict:
    queue = rows("asteroids/hunts/adopt-packed.csv", root)
    near, belt = ([r for r in rows("asteroids/hunts/adopt-queue.csv", root) if r["kind"] == k] for k in ("near Earth", "main belt"))
    fits = sum(r["fits"] == "yes" for r in belt)
    ready = sum(r["in_the_queue"] == "yes" for r in queue)
    return {
        "looks": ["As fotos do ZTF tiradas antes do primeiro registro de cada asteroide conhecido, somadas no lugar onde ele devia estar",
                  "Todo dia, os pedaços do \"Adote\" que já têm cinco respostas de visitantes"],
        "done": f"{many(searched('asteroids', root), 'pedaço', 'pedaços')} de céu com busca própria, e {n(ready)} asteroides na fila do \"Adote\"",
        "left": f"cinco respostas para cada um dos {n(ready)} asteroides da fila",
        "not": [("A fila do \"Adote\", antes das cinco respostas", "Quem olha primeiro é o visitante. É regra do dono", n(ready)),
                ("Asteroides que não couberam na fila", "Fotos boas de menos, ou ruído fora do limite", n(len(queue) - ready)),
                ("Asteroides próximos da Terra que não servem", "Têm fotos antigas de menos, ou a soma ficaria fraca demais", f"{n(sum(r['fits'] == 'no' for r in near))} de {n(len(near))}"),
                ("O cinturão principal", f"Só {n(len(belt))} de {n(BELT)} foram sorteados, e {fits} servem. O número ao lado é uma conta a partir do sorteio", f"cerca de {n(round(BELT * fits / len(belt), -2))}"),
                ("Asteroide que ninguém conhece", "A busca parte de uma órbita já calculada. A procura no escuro existe para um pedaço só", "não se conta")]}


def worlds(root: Path) -> dict:
    ground = sum(float(r["km2"]) for f in ("hunt-pieces.csv", "hunt2-pieces.csv") for r in rows(f"worlds/hunts/{f}", root))
    pairs = len(rows("worlds/hunts/daily-pairs.csv", root))
    opened = len(rows("worlds/hunts/checked-daily-second.csv", root))
    return {
        "looks": ["Pares de fotos do satélite LRO do mesmo chão da Lua, tiradas com anos de diferença"],
        "done": f"{n(searched('worlds', root))} faixas da Lua, {n(ground)} km²",
        "left": f"{1 - ground / MOON:.2%} da Lua".replace(".", ","),
        "not": [("O resto da Lua", "Cada faixa pede duas fotos boas, com o Sol na mesma altura", f"{MOON / 1e6:.1f} milhões de km²".replace(".", ",")),
                ("Pares já escolhidos e ainda fechados", "A busca diária está desligada: as duas regras falharam nos próprios testes", f"{n(pairs - opened)} de {n(pairs)}"),
                ("Perto dos polos, além de 50 graus", "A regra só sorteia lugares até 50 graus. Mais perto dos polos as sombras são longas", "quase um quarto da Lua"),
                ("Buracos de menos de 5 metros", "Ficam menores que o detalhe da foto", "não se conta"),
                ("Marte", "Só histórias. Não há busca", "não se conta")]}


OF = {"planets": planets, "witness": witness, "stars": stars, "asteroids": asteroids, "worlds": worlds}


# ---------------------------------------------------------------- the sources

def sources(project: str, root: Path = ROOT) -> list[dict]:
    out = rows(f"{project}/hunts/sources.csv", root)
    for r in out:
        if r["state"] not in ("used", "missing", "tried") or not r["why"] or r["since"] and not re.fullmatch(r"\d{4}-\d\d-\d\d", r["since"]):
            raise ValueError(f"modules/{project}/hunts/sources.csv: {r}")
    return out


def turned_on(first: str, root: Path = ROOT) -> str:
    """One line for the notice: the sources that were turned on from that day on."""
    try:
        new = [f"{r['source']}, em {NAMES[p]}" for p in OF for r in sources(p, root) if r["state"] == "used" and r["since"] >= first]
    except (OSError, ValueError, KeyError) as e:
        print(f"the sources: {type(e).__name__} {e}", file=sys.stderr)
        return ""
    return f"Fontes que ligaram nesta semana: {'; '.join(new) or 'nenhuma'}."


# ---------------------------------------------------------------- the page

def page(root: Path = ROOT) -> str:
    every = {p: OF[p](root) for p in OF}
    out = ["# Cobertura: o que cada projeto olha, e o que não olha", "",
           "Feita por `python tools/coverage/coverage.py`, a partir das tabelas das caçadas. Não edite aqui.", "",
           "O que muda todo dia, como o tamanho da fila da Testemunha, está no aviso de segunda, em \"Ver detalhes\".", "",
           "| Projeto | Já olhamos | Falta | Fontes que usamos | Fontes que faltam, e por quê |", "| --- | --- | --- | --- | --- |"]
    for p, x in every.items():
        used, wanted = ([r for r in sources(p, root) if (r["state"] == "used") == s] for s in (True, False))
        out.append(f"| {NAMES[p]} | {x['done']} | {x['left']} | {'; '.join(r['source'] for r in used)} | {' '.join(r['source'] + (' (tentada)' if r['state'] == 'tried' else '') + ': ' + r['why'][0].lower() + r['why'][1:].rstrip('.') + '.' for r in wanted) or 'nenhuma'} |")
    for p, x in every.items():
        out += ["", f"## {NAMES[p]}", "", "**Olha:**", "", *(f"- {t}" for t in x["looks"]), "", "| Não olha | Por quê | Quanto |", "| --- | --- | ---: |", *(f"| {a} | {b} | {c} |" for a, b, c in x["not"])]
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- the notice of Monday

def day(d: str) -> str:
    return "/".join(reversed(d.split("-")))


def waiting(state: Path) -> str:
    """The queue of Witness today, from its own memory in the branch `daily`."""
    def read(name: str) -> list[dict]:
        file = state / "state/witness-search" / name
        return json.loads(file.read_text("utf8")) if file.is_file() else []
    places, nights = ([x for x in read(f) if x["answer"] == "waiting"] for f in ("places.json", "nights.json"))
    if not places and not nights:
        return "A fila está vazia"
    said = " e ".join([many(len(places), "lugar", "lugares")] * bool(places) + [many(len(nights), "noite inteira", "noites inteiras")] * bool(nights))
    return f"Na fila: {said}, desde a noite de {day(min(x['night'] for x in places + nights))}"


def line(project: str, state: Path, root: Path = ROOT) -> str:
    """What is left, for one line of the notice. If a table does not open, the notice goes out without it."""
    try:
        left = OF[project](root)["left"]
        return f"{waiting(state)}. Falta: {left}." if project == "witness" else f"Falta: {left}."
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"the coverage of {project}: {type(e).__name__} {e}", file=sys.stderr)
        return ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    new, old = page(), PAGE.read_text("utf8") if PAGE.exists() else ""
    if parser.parse_args().check:
        print("The coverage is up to date" if old == new else "docs/coverage.md is old: run python tools/coverage/coverage.py")
        return int(old != new)
    PAGE.write_text(new, "utf8", newline="\n")
    print(f"{PAGE.relative_to(ROOT).as_posix()} written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
