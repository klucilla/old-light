"""The eight candidates, asked to the photometry service of ZTF in one request. The rules are in hunts/zfps-eight.md.

    python -X utf8 zfps.py test       # shows what would be sent. It opens no connection
    python -X utf8 zfps.py send       # only the owner runs this one. It asks for the e-mail and the two passwords, hidden
    python -X utf8 zfps.py check      # right after: did the request really get in? It changes nothing there
    python -X utf8 zfps.py fetch      # when the service says it is ready: brings the files to raw/zfps/
    uv run --locked python -X utf8 -m witness.zfps compare [folder]   # applies the rule. Run it twice

All but the last one need nothing but Python. The passwords live only in memory while the program runs: they are never an
argument, a file, a variable of the system or a line on the screen. The page of results takes the password in its
address, so this program never prints that address or the text of an error, only the kind of error. What the service answers
is kept in raw/zfps/, which git ignores, with the e-mail and the passwords taken out.
"""
import base64
import csv
import getpass
import hashlib
import html
import http.client
import json
import math
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
RAW, SENT, RESULT = HOME / "raw" / "zfps", HOME / "hunts" / "zfps-sent.json", HOME / "hunts" / "zfps-eight.csv"
SITE = "https://ztfweb.ipac.caltech.edu"
SUBMIT, STATUS = f"{SITE}/cgi-bin/batchfp.py/submit", f"{SITE}/cgi-bin/getBatchForcedPhotometryRequests.cgi"
NEWS = f"{SITE}/batchfp.html"  # where the service says if it is down, or if the password of the site changed
SITE_USER = "ztffps"  # the same for everybody, printed in the guide
WORD, WAIT, NEAR = "ENVIAR", 90, 10  # the word that confirms, the days that the guide asks between equal positions, and how many arcseconds still are the same one

PLACES = {"SN 2024ahv": (244.6929770, 7.4124595), "SN 2021qvv": (187.0121521, 9.8028668), "SN 2021smj": (186.6940138, 8.8826864),
          "SN 2022ubg": (42.7431321, 41.0621203), "SN 2021bhd": (207.0615172, 68.0897023), "SN 2020xqj": (180.9564023, 29.7171323),
          "SN 2022acfz": (114.3969420, 35.6056348), "SN 2024jz": (233.2702313, -1.6251732)}
WEAK = {"SN 2024jz"}  # judged by the rule of its own
START, END = 2458200.5, 2461375.5  # 23 March 2018 and 1 December 2026
SPAN = "23/03/2018 a 01/12/2026"

# The photos of the claims: exposure, MJD, filter, our brightness, our error, on the scale where the magnitude is 25 - 2.5 log10.
OURS = {
    "SN 2024ahv": [("20240114525150", 60323.52515, "i", 825.659, 63.569)],
    "SN 2021qvv": [("20210622192593", 59387.19260, "r", 1090.321, 22.666), ("20210622250104", 59387.25022, "r", 1103.739, 26.173),
                   ("20210622279155", 59387.27916, "g", 512.740, 53.701), ("20210622280093", 59387.28010, "g", 550.307, 49.034)],
    "SN 2021smj": [("20210707206111", 59402.20612, "g", 195.484, 17.026), ("20210707215405", 59402.21541, "r", 242.346, 17.810)],
    "SN 2022ubg": [("20220901420602", 59823.42068, "g", 42.536, 6.235), ("20220901474792", 59823.47484, "r", 91.540, 5.965), ("20220903468600", 59825.46860, "g", 69.226, 5.825),
                   ("20220905436644", 59827.43664, "g", 76.391, 6.348), ("20220905467407", 59827.46742, "r", 175.457, 6.092)],
    "SN 2021bhd": [("20210117478796", 59231.47882, "r", 104.278, 8.259), ("20210118446227", 59232.44625, "i", 231.098, 12.231)],
    "SN 2020xqj": [("20201017519931", 59139.51993, "r", 1737.328, 16.106), ("20201017524688", 59139.52469, "r", 1795.210, 17.360), ("20201017529444", 59139.52944, "r", 1758.565, 17.718)],
    "SN 2022acfz": [("20221130392917", 59913.39294, "i", 568.470, 17.294)],
    "SN 2024jz": [("20240102554549", 60311.55455, "r", 143.099, 32.683), ("20240102557049", 60311.55706, "r", 135.247, 29.115), ("20240102559560", 60311.55956, "r", 145.252, 27.043),
                  ("20240102562060", 60311.56206, "r", 130.098, 30.956), ("20240102564572", 60311.56457, "r", 152.475, 27.064)],
}
SPOT = {"SN 2024ahv": (482, 16, 4), "SN 2021qvv": (525, 6, 3), "SN 2021smj": (525, 3, 1), "SN 2022ubg": (699, 12, 4), "SN 2021bhd": (845, 8, 4),
        "SN 2020xqj": (671, 2, 3), "SN 2022acfz": (663, 16, 4), "SN 2024jz": (429, 11, 2)}  # field, CCD, quadrant
FIRST = {"SN 2024ahv": 60325.85154, "SN 2021qvv": 59388.25699, "SN 2021smj": 59402.28600, "SN 2022ubg": 59835.53825, "SN 2021bhd": 59242.58800,
         "SN 2020xqj": 59140.69100, "SN 2022acfz": 59913.47551, "SN 2024jz": 60314.64131}  # MJD of the first record in the TNS
SAME, DIFFER, ZERO = 25 / 86400, 0.05, 25.0
COLUMNS = ["supernova", "photo", "mjd", "filter", "ours", "our_error", "theirs", "their_error", "factor", "zero_level", "zero_photos", "signal", "difference", "answer"]


# ---- the request

def form(email: str, password: str) -> dict[str, str]:
    """The fields of appendix A of the guide, with the same names and the same way of writing the numbers."""
    return {"ra": json.dumps([p[0] for p in PLACES.values()]), "dec": json.dumps([p[1] for p in PLACES.values()]),
            "jdstart": json.dumps(START), "jdend": json.dumps(END), "email": email, "userpass": password}


def summary() -> str:
    lines = ["Pedido ao serviço de fotometria do ZTF", "", "  Posições:"]
    lines += [f"    {n}   RA {ra:.7f}   Dec {dec:.7f}" for n, (ra, dec) in PLACES.items()]
    lines += [f"  Período: {SPAN} (JD {START} a {END})", "", f"  Endereço: {SUBMIT}", f"  Usuário do site: {SITE_USER}, com a senha do site", "  Campos do formulário:"]
    return "\n".join(lines + [f"    {k} = {v}" for k, v in form("<seu e-mail, escondido>", "<sua senha pessoal, escondida>").items()])


def hidden(question: str) -> str:
    """Asks without showing. Pasting with Ctrl+V in an old window gives an invisible letter, so that is refused."""
    answer = getpass.getpass(question).strip()
    if not answer or not answer.isprintable():
        raise SystemExit("Veio vazio ou com um caractere invisível. Nada foi enviado. Tente de novo, digitando ou colando com o botão direito.")
    return answer


def window() -> bool:
    """Is a person in front of a real window? Windows says yes to isatty even when the input is empty, so there we ask the console."""
    if sys.platform != "win32":
        return sys.stdin.isatty()
    import ctypes
    import msvcrt
    try:
        handle = msvcrt.get_osfhandle(sys.stdin.fileno())
    except (OSError, ValueError):
        return False
    return bool(ctypes.windll.kernel32.GetConsoleMode(ctypes.c_void_p(handle), ctypes.byref(ctypes.c_uint32())))


def who() -> tuple[str, str, str]:
    if not window():
        raise SystemExit("Abra uma janela do PowerShell e rode lá: aqui as senhas apareceriam. Nada foi enviado.")
    print("\nO que você digitar agora não aparece na tela.")
    email = hidden("E-mail cadastrado no serviço: ")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise SystemExit("Isso não parece um e-mail. Nada foi enviado.")
    if hidden("O mesmo e-mail, mais uma vez: ") != email:
        raise SystemExit("Os dois e-mails não são iguais. Nada foi enviado.")
    return email, hidden("Senha do site (a mesma para todos, está no guia): "), hidden("Senha pessoal (a que chegou no seu e-mail): ")


class Stay(urllib.request.HTTPRedirectHandler):
    """The passwords go to one address only: if the service points to another, we stop."""

    def redirect_request(self, *_):
        return None


class NoAnswer(Exception):
    """The connection failed. It carries only the kind of error, never its text."""


def ask(url: str, site_password: str, fields: dict[str, str] | None = None, wait: int = 120) -> tuple[int, bytes]:
    key = base64.b64encode(f"{SITE_USER}:{site_password}".encode()).decode()
    body = urllib.parse.urlencode(fields).encode() if fields else None
    request = urllib.request.Request(url, data=body, headers={"Authorization": f"Basic {key}", "User-Agent": "Mozilla/5.0 (research script)"})
    try:
        with urllib.request.build_opener(Stay).open(request, timeout=wait) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, b""
    except (OSError, ValueError, http.client.HTTPException) as error:
        kind = type(error).__name__
    raise NoAnswer(kind)


def keep(name: str, body: bytes, secrets: tuple[str, ...]) -> str:
    """Writes what the service answered without the e-mail and the passwords, in any of the ways a page may write them."""
    text = body.decode("utf-8", "replace")
    for s in sorted(secrets, key=len, reverse=True):
        for way in {s, html.escape(s), urllib.parse.quote(s), urllib.parse.quote(s, safe=""), urllib.parse.quote_plus(s)}:
            text = re.sub(re.escape(way), "[hidden]", text, flags=re.IGNORECASE)
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / name).write_text(text, encoding="utf-8", newline="\n")
    return text


def complains(text: str) -> bool:
    return bool(re.search(r"error|invalid|incorrect|denied|not (?:registered|found|recognized|valid)|unknown|fail", re.sub(r"<[^>]+>", " ", text), re.IGNORECASE))


def copies() -> list[Path]:
    """The list of what was sent, in this copy of the project and in the others of this computer: a request from one of them counts for all."""
    root = HOME.parents[1]
    main = next((p.parent for p in root.parents if p.name == ".claude"), root)
    homes = {HOME, *(r / "modules" / "witness" for r in (main, *sorted((main / ".claude" / "worktrees").glob("*"))))}
    return [SENT, *sorted(f for h in homes if (f := h / "hunts" / SENT.name) != SENT and f.exists())]


def requests(file: Path) -> list[dict]:
    return json.loads(file.read_text(encoding="utf-8"))["requests"] if file.exists() else []


def note(state: str, new: bool = False) -> None:
    """Writes the state of the request that is being made. The older ones stay in the file."""
    old = requests(SENT)
    line = {"state": state, "when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "seconds": int(time.time()), "jdstart": START, "jdend": END, "places": PLACES}
    SENT.write_text(json.dumps({"requests": [*(old if new else old[:-1]), line]}, indent=1) + "\n", encoding="utf-8", newline="\n")


def apart(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Arcseconds between two places."""
    return 3600 * math.hypot((abs(a[0] - b[0] + 180) % 360 - 180) * math.cos(math.radians(a[1])), a[1] - b[1])


def blocked() -> str | None:
    """A place that left in a request, or that may have left, cannot go in another one for 90 days."""
    for file in copies():
        try:
            for last in requests(file):
                days = (time.time() - last["seconds"]) / 86400
                if last["state"].startswith("refused") or days >= WAIT:
                    continue
                same = [n for n, p in PLACES.items() if any(apart(p, q) < NEAR for q in last["places"].values())]
                if same:
                    return (f"Já existe um pedido de {last['when'][:10]} ({last['state']}) com {', '.join(same)}. O guia pede {WAIT} dias sem repetir uma posição: "
                            f"faltam {math.ceil(WAIT - days)}. Nada foi enviado. Fale com a luz-0-maestro.")
        except (ValueError, KeyError, TypeError, AttributeError, OSError):
            return f"Não consegui ler a lista do que já foi enviado ({file.name}). Sem ela, não dá para saber se repete. Nada foi enviado. Fale com a luz-0-maestro."
    return None


def send() -> None:
    if why := blocked():
        raise SystemExit(why)
    print(summary())
    print(f"\nAntes de seguir: abra {NEWS} e veja se há aviso de parada ou de senha nova do site.\nE só siga se a luz-0-maestro disse que ninguém está usando o IRSA.")
    email, site_password, password = who()
    if input(f"\nPara enviar, escreva {WORD} e aperte Enter. Qualquer outra coisa cancela: ").strip() != WORD:
        raise SystemExit("Cancelado. Nada foi enviado.")
    note("unknown: it left, and no answer was written down", new=True)
    try:
        status, body = ask(SUBMIT, site_password, form(email, password))
    except NoAnswer as error:
        note(f"unknown: no answer ({error})")
        raise SystemExit(f"O serviço não respondeu ({error}). O pedido pode ter chegado: não repita. Espere o e-mail deles e avise a luz-0-maestro.") from None
    if status == 200:
        bad = complains(keep("reply.txt", body, (email, site_password, password)))
        note("unknown: the service answered 200, and the text seems to complain" if bad else "sent: the service answered 200")
        print("O serviço recebeu a conexão (200)" + (", mas o texto da resposta parece reclamar de algo." if bad else ".") +
              " Isso ainda não prova que o pedido entrou.\nNão envie de novo. Rode agora o mesmo comando com check no lugar de send.")
    elif 400 <= status < 500 and status != 408:
        note(f"refused: the service answered {status}")
        raise SystemExit(f"O serviço recusou ({status}). " + ("A senha do site não confere. " if status == 401 else "") + "O pedido não entrou. Avise a luz-0-maestro.")
    else:
        note(f"unknown: the service answered {status}")
        raise SystemExit(f"O serviço deu uma resposta que não esperávamos ({status}). O pedido pode ter entrado: não repita. Avise a luz-0-maestro.")


def page(option: str, email: str, site_password: str, password: str) -> str:
    """The guide puts the e-mail and the password in this address. It is built here, used once, and never shown."""
    query = urllib.parse.urlencode({"email": email, "userpass": password, "option": option, "action": "Query Database"})
    status, body = ask(f"{STATUS}?{query}", site_password, wait=600)
    if status != 200:
        raise SystemExit(f"O serviço respondeu {status}" + (": a senha do site não confere." if status == 401 else ".") + " Nada mudou lá.")
    return keep(f"{option.split()[0].lower()}.html", body, (email, site_password, password))


def check() -> None:
    """Appendix B of the guide: the list of jobs is the proof that the request got in."""
    print("Pergunta ao serviço se o pedido entrou. Isto não faz um pedido novo, e pode demorar alguns minutos.")
    secrets = who()
    try:
        texts = {"na fila": page("Pending jobs", *secrets), "recentes": page("All recent jobs", *secrets)}
    except NoAnswer as error:
        raise SystemExit(f"O serviço não respondeu ({error}). Pode tentar mais tarde.") from None
    for where, text in texts.items():
        seen = [n for n, (ra, _) in PLACES.items() if re.search(rf"(?<!\d){math.floor(ra * 1000) / 1000:.3f}\d*", text)]
        print(f"  {where}: {len(seen)} de {len(PLACES)}" + (f" ({', '.join(seen)})" if seen else "") + (". O texto parece reclamar de algo" if complains(text) else ""))
    print("A lista do serviço pode atrasar até uma hora. Se depois disso nada aparecer, avise a luz-0-maestro e não envie de novo.")


def fetch() -> None:
    print("Busca o resultado do pedido. Isto não faz um pedido novo, e pode demorar alguns minutos.")
    email, site_password, password = who()
    try:
        text = page("All recent jobs", email, site_password, password)
        paths = {m[1]: m[0] for m in re.finditer(r"/ztf/ops/[\w./-]+?/(batchfp_req\d+_lc\.txt)\b", text)}
        if not paths:
            raise SystemExit("Ainda não há arquivo pronto, ou o e-mail e a senha pessoal não conferem. Nada foi baixado.")
        RAW.mkdir(parents=True, exist_ok=True)
        for name, path in paths.items():
            (code, one), (again, two) = ask(SITE + path, site_password, wait=600), ask(SITE + path, site_password, wait=600)
            if code != 200 or again != 200 or one != two:
                raise SystemExit(f"{name}: as duas cópias não são iguais, ou uma não veio. Rode fetch de novo.")
            (RAW / name).write_bytes(one)
            print(f"{name}: {len(one)} bytes, duas cópias iguais")
    except NoAnswer as error:
        raise SystemExit(f"O serviço não respondeu ({error}). Pode tentar mais tarde.") from None
    print("Pronto. Avise a luz-2: ela compara com a regra.")


# ---- the comparison

def table(text: str) -> list[dict[str, str]]:
    """The lines of one file. The names of the columns are in the only line that has them all, with or without # and commas."""
    names, rows = None, []
    for line in text.splitlines():
        if names is None:
            cells = [c for c in re.split(r"[,\s]+", line.strip().lstrip("#")) if c]
            if {"field", "jd", "zpdiff", "forcediffimflux"} <= set(cells):
                names = cells
        elif not line.lstrip().startswith("#") and line.strip():
            cells = line.split()  # only spaces here: one cell can hold several codes, as in 57,58
            if len(cells) != len(names):
                raise ValueError("a line does not have the same number of columns as the names")
            rows.append(dict(zip(names, cells)))
    if not names:
        raise ValueError("no line with the names of the columns")
    return rows


def number(row: dict, name: str) -> float:
    try:
        value = float(row[name])
    except (KeyError, ValueError):
        return math.nan
    return math.nan if value <= -99998 else value


def usable(row: dict) -> bool:
    codes = set(re.split(r"\D+", row.get("procstatus", ""))) - {""}
    values = [number(row, n) for n in ("forcediffimflux", "forcediffimfluxunc", "zpdiff", "infobitssci", "scisigpix", "sciinpseeing")]
    return (bool(codes) and codes <= {"0", "57", "58"} and all(map(math.isfinite, values))
            and values[1] > 0 and values[3] < 33554432 and values[4] <= 25 and values[5] <= 4)


def spread(values: list[float]) -> float:
    """Half the distance between the 16th and the 84th percentiles, as in the guide."""
    cuts = statistics.quantiles(values, n=100, method="inclusive")
    return (cuts[83] - cuts[15]) / 2


def ground(rows: list[dict], first: float) -> dict[str, tuple[float | None, float, int]]:
    """For each filter: the zero level, the factor of the error, and the number of photos behind them."""
    out = {}
    for band in "gri":
        mine = [r for r in rows if r["band"] == band and r["usable"]]
        quiet = [r for r in mine if r["mjd"] < first - 30]
        if len(quiet) < 30:
            quiet += [r for r in mine if r["mjd"] > first + 400]
        if len(quiet) < 10:
            out[band] = (None, math.nan, len(quiet))
            continue
        level = statistics.median(r["flux"] for r in quiet)
        chi = [c for r in quiet if math.isfinite(c := number(r, "forcediffimchisq")) and c > 0]
        factor = max(1.0, math.sqrt(statistics.fmean(chi))) if chi else 1.0
        out[band] = (level, factor * max(1.0, spread([(r["flux"] - level) / (r["error"] * factor) for r in quiet])), len(quiet))
    worst = max((f for _, f, _ in out.values() if math.isfinite(f)), default=1.0)
    return {b: (level, f if math.isfinite(f) else worst, n) for b, (level, f, n) in out.items()}


def ready(rows: list[dict], spot: tuple[int, int, int]) -> list[dict]:
    """The lines of one field, CCD and quadrant, with brightness and error put on our scale."""
    out = []
    for r in rows:
        if tuple(int(number(r, k)) if math.isfinite(number(r, k)) else -1 for k in ("field", "ccdid", "qid")) != spot:
            continue
        k = 10 ** (0.4 * (ZERO - number(r, "zpdiff")))
        out.append(r | {"mjd": number(r, "jd") - 2400000.5, "band": r["filter"][-1].lower(), "usable": usable(r),
                        "flux": number(r, "forcediffimflux") * k, "error": number(r, "forcediffimfluxunc") * k})
    return out


def answer(signal: float, error: float, flux: float, ours: float, noise: float) -> tuple[str, float]:
    """One usable photo: what the rule says, and how many errors apart the two numbers are. `flux` still has its zero level, as ours."""
    off = (flux - ours) / math.sqrt(noise**2 + error**2 + (DIFFER * ours) ** 2)
    if signal >= 5:
        return ("matches" if abs(off) <= 3 else "seen, brightness differs"), off
    if signal >= 3:
        return "weak", off
    return ("not there" if 5 * error < ours else "not checked: too shallow"), off


def judge(name: str, rows: list[dict]) -> tuple[list[dict], str]:
    """One line for each photo of the claim, then the photos of the 30 days before, and the verdict of the supernova."""
    rows = ready(rows, SPOT[name])
    base, lines, held = ground(rows, FIRST[name]), [], []

    def line(photo: str, mjd: float, band: str, mine: tuple[float, float] | None, r: dict | None, said: str = "") -> dict:
        out = dict.fromkeys(COLUMNS, "") | {"supernova": name, "photo": photo, "mjd": f"{mjd:.5f}", "filter": band, "answer": said}
        if mine:
            out |= {"ours": mine[0], "our_error": mine[1]}
        if r and r["usable"]:
            level, factor, n = base[band]
            error, signal = r["error"] * factor, (r["flux"] - (level or 0)) / (r["error"] * factor)
            out |= {"theirs": round(r["flux"], 3), "their_error": round(error, 3), "factor": round(factor, 3), "zero_level": "" if level is None else round(level, 3),
                    "zero_photos": n, "signal": round(signal, 2)}
            if mine:
                out["answer"], off = answer(signal, error, r["flux"], *mine)
                out["difference"] = round(off, 2)
                if signal >= 5:
                    held.append((r["flux"] / mine[0], math.hypot(error / mine[0], r["flux"] * mine[1] / mine[0] ** 2)))
            else:
                out["answer"] = "before: a lead" if signal >= 5 else "before: quiet"
        return out

    for photo, mjd, band, ours, noise in OURS[name]:
        near = sorted((r for r in rows if r["band"] == band and abs(r["mjd"] - mjd) < SAME), key=lambda r: abs(r["mjd"] - mjd))
        r = near[0] if near else None
        lines.append(line(photo, mjd, band, (ours, noise), r, "" if r and r["usable"] else "not checked: " + ("not usable" if r else "missing")))
    said = [x["answer"] for x in lines]
    start = OURS[name][0][1]
    before = [line("", r["mjd"], r["band"], None, r) for r in sorted(rows, key=lambda r: r["mjd"]) if r["usable"] and start - 30 <= r["mjd"] < start - SAME]
    if name in WEAK:
        return lines + before, faint(name, lines, held, rows, base)
    return lines + before, verdict(name, said, lines, held)


def scale(held: list[tuple[float, float]]) -> float | None:
    """Theirs divided by ours, when that is the same number for all the photos within 3 errors."""
    if len(held) < 2:
        return None
    weights = [1 / e**2 for _, e in held]
    mean = sum(w * q for w, (q, _) in zip(weights, held)) / sum(weights)
    return mean if all(abs(q - mean) <= 3 * e for q, e in held) else None


def faint(name: str, lines: list[dict], held: list[tuple[float, float]], rows: list[dict], base: dict) -> str:
    """The rule of SN 2024jz, in hunts/zfps-eight.md. The first line that is true decides."""
    signals = [float(x["signal"]) for x in lines if x["signal"] != ""]
    if len(signals) < 3:
        return f"not checked ({len(signals)} of {len(lines)} photos usable)"
    if statistics.fmean(signals) < 3:
        return "the service does not see it"
    level, factor, _ = base[lines[0]["filter"]]
    nights = {}
    for r in rows:
        if r["usable"] and r["band"] == lines[0]["filter"] and r["mjd"] < FIRST[name] - 30 and (r["flux"] - (level or 0)) / (r["error"] * factor) >= 5:
            nights[int(r["mjd"])] = nights.get(int(r["mjd"]), 0) + 1
    said = [x["answer"] for x in lines]
    why = [w for w, bad in (("fewer than two photos at 5", len(held) < 2), ("a photo does not have it", "not there" in said),
                            ("the brightness differs", "seen, brightness differs" in said and scale(held) is None), ("the place invents stars", max(nights.values(), default=0) >= 2)) if bad]
    return f"still weak: {', '.join(why)}" if why else "confirmed by the service"


def verdict(name: str, said: list[str], lines: list[dict], held: list[tuple[float, float]]) -> str:
    failed = [s for s in said if s in ("weak", "not there")]
    if said[0].startswith("not checked"):
        return "not checked" + (", and another photo fails" if failed else "")
    if said[0] in ("weak", "not there"):
        return "the first photo fails"
    alone = ", but the only photo is below 10" if len(said) == 1 and float(lines[0]["signal"]) < 10 else ""
    if failed:
        return "the first photo holds and another fails"
    if "seen, brightness differs" not in said:
        return "matches" + alone
    if (mean := scale(held)) is not None:
        return f"seen, only the scale differs ({mean:.3f})"
    return "seen, brightness differs" + alone


def compare(folder: Path | None = None, read: Callable[[Path], bytes] | None = None) -> None:
    if read is None:
        from witness.disk import disk as read
    everything, verdicts = [], {}
    for path in sorted((folder or RAW).glob("*_lc.txt")):
        body = read(path)
        rows = table(body.decode("utf-8", "replace"))
        # Two of the places share a field, but no two share field, CCD and quadrant: the photos of the claim tell whose file it is.
        found = [n for n in PLACES if sum(any(r["band"] == b and abs(r["mjd"] - m) < SAME for r in ready(rows, SPOT[n])) for _, m, b, _, _ in OURS[n]) > 0]
        if len(found) != 1 or found[0] in verdicts:
            raise SystemExit(f"{path.name}: this file belongs to {found or 'none of the eight'}. Look at it before going on.")
        lines, verdicts[found[0]] = judge(found[0], rows)
        everything += lines
        print(f"{found[0]}: {verdicts[found[0]]}   ({len(rows)} photos, sha256 {hashlib.sha256(body).hexdigest()[:16]})")
    for name in PLACES:
        if name not in verdicts:
            print(f"{name}: no file. Not checked")
    if everything:
        with RESULT.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
            w.writeheader()
            w.writerows(everything)


def test() -> None:
    print("TESTE: nada é enviado e nenhuma conexão é aberta.\n")
    print(summary())
    print("\n" + (blocked() or f"Com send, o programa pergunta o e-mail e as duas senhas, escondidos, e só envia depois da palavra {WORD}."))


if __name__ == "__main__":
    steps = {"test": test, "send": send, "check": check, "fetch": fetch, "compare": compare}
    step, *rest = sys.argv[1:] or [""]
    if step not in steps or len(rest) > (step == "compare"):
        raise SystemExit(__doc__)
    if step in ("test", "compare"):
        steps[step](*map(Path, rest))
        raise SystemExit
    again = " Não repita o envio: avise a luz-0-maestro." if step == "send" else " Nada mudou no serviço."
    try:
        steps[step]()
    except KeyboardInterrupt:
        raise SystemExit("\nInterrompido." + (" Se você já tinha escrito a palavra de confirmação, não repita: avise a luz-0-maestro." if step == "send" else "")) from None
    except Exception as error:  # the text of an error could carry an address with the password in it
        raise SystemExit(f"O programa parou ({type(error).__name__}).{again}") from None
