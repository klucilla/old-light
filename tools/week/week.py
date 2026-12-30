"""The week, without the AI: the facts that code gathers, the one notice of Monday, and what is written down after it. The rule is in docs/rhythm.md.

    python week.py due     --state <branch daily> [--runs runs.json --me <run>]     prints go=yes when the notice of this week is still owed, and no other run of the clock is on its way
    python week.py out     --state <branch daily> --facts facts.json                prints yes when the notice of that week is already out
    python week.py facts   --state <branch daily> --hub <folder> --out facts.json [--trial]
    python week.py notice  --facts facts.json [--answers answers.json] --out notice.md
    python week.py keep    --state <branch daily> --facts facts.json [--answers answers.json] [--notice <address>]
    python week.py drafted --state <branch daily> --tag v2027.01 --notice <address>    a draft of a version waits for the owner
    python week.py on                                                               prints yes or no: is the weekly hour on?

`keep` is the only step that writes in the state. In a trial it writes only what the AI cost, because that money is real.
Nothing that the AI says changes a lead, takes one out of the queue, or keeps one in it.
"""
import argparse
import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/outbox"))
sys.path.insert(0, str(ROOT / "tools/check"))
sys.path.insert(0, str(ROOT / "tools/coverage"))
import check  # noqa: E402
import coverage  # noqa: E402
import outbox  # noqa: E402

FIRST = dt.date(2027, 1, 4)  # the Monday of the first notice of all: the owner said yes in the middle of a week, on 29 December 2026
ON = True  # the owner said yes. The clock (.github/workflows/clock.yml) wakes week.yml and draft.yml
CAP = 10.0  # dollars in one month
WHERE = "luz-0-maestro"  # the session where the owner answers
CLOCK, LONG = "week, by the clock", 8  # the name of a run that the clock started, and the hours after which it is stuck: a slow one takes less than seven
REPO = "https://github.com/klucilla/old-light"
OURS = {"klucilla", "app/dependabot", "dependabot[bot]", "github-actions[bot]", "app/github-actions"}  # whose words may go to the reviewer and to the notice
BRASILIA = dt.timezone(dt.timedelta(hours=-3))
NAMES = {"planets": "Planetas", "witness": "Testemunha", "stars": "Estrelas", "asteroids": "Asteroides", "worlds": "Mundos"}
SEARCHING = ("planets", "witness", "stars", "asteroids", "worlds")
OPINION = {"planets", "witness", "stars"}  # the projects whose leads have a written meaning in tools/check/check.py: MEANS
SAY = {"approve": "sim", "do_not_approve": "não", "ask": "pergunte antes"}
WHAT = {"planets": "na lista de planetas", "witness": "uma estrela que explodiu", "stars": "uma estrela nas chapas antigas", "asteroids": "um ponto que anda, no \"Adote\"", "worlds": "um lugar na Lua"}
DOUBT = {  # why a lead may be wrong, while nobody has looked at it
    "planets": "A nossa conta pode não valer neste caso, ou o artigo pode explicar a diferença.",
    "witness": "A luz pode ser da galáxia, de uma vizinha ou de um defeito da foto.",
    "stars": "Pode ser um defeito da chapa, ou uma vizinha grudada nela.",
    "asteroids": "Pode ser só o ruído das fotos somadas.",
    "worlds": "Pode ser só o Sol em outro ângulo, e não uma mudança.",
}
SAID = {"LROC team": "a equipe da câmera LROC, da Lua"}  # who gets a message, when its name is not the name of a catalog
ROBOTS = {"site": "A publicação do site", "daily": "A coleta do dia", "catalog-diary": "O diário dos catálogos", "doubts": "O aviso das contestações", "clock": "O relógio dos robôs", "week": "O aviso da semana",
          "slow-search": "A busca demorada", "draft": "O rascunho do Zenodo", "ai-key": "O exame da IA"}
SESSIONS = {"luz-0": "a montagem", "luz-1": "Planetas", "luz-2": "Testemunha", "luz-3": "Estrelas", "luz-4": "Asteroides", "luz-5": "Mundos"}


def load(path: Path | None, empty):
    try:
        return json.loads(path.read_text("utf8")) if path and path.is_file() else empty
    except ValueError:
        return empty


def monday(now: dt.datetime) -> dt.date:
    day = now.astimezone(BRASILIA).date()
    return day - dt.timedelta(days=day.weekday())


def day(d) -> str:
    return f"{dt.date.fromisoformat(str(d)[:10]):%d/%m/%Y}"


def days(n: int) -> str:
    return "hoje" if n == 0 else "há 1 dia" if n == 1 else f"há {n} dias"


def weeks(state: Path) -> list[dict]:
    return [load(f, {}) for f in sorted(state.glob("week/????-??-??.json"))]


def on_its_way(runs: list[dict] | None, me: int, now: dt.datetime) -> bool:
    """Is an older run of the clock still working on it? On 29 December 2026 GitHub left a run waiting for good, could not cancel it, and what came behind it
    never started. So the runs of the clock do not wait in a line, and one that has not ended after LONG hours does not count."""
    age = lambda r: (now - dt.datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00"))).total_seconds() / 3600  # noqa: E731
    return any(r["status"] != "completed" and r["displayTitle"] == CLOCK and r["databaseId"] < me and age(r) < LONG for r in runs or [])


def is_out(state: Path, week: str) -> bool:
    return (state / "week" / f"{week}.json").is_file()


def due(state: Path, now: dt.datetime) -> bool:
    """From four in the morning of Monday, in Brasilia, until the notice goes out. The clock ticks every three hours, and the notice waits for nine.
    A Monday that failed is tried again on the next days, and so is the first one."""
    here = now.astimezone(BRASILIA)
    return ON and here.date() >= FIRST and not is_out(state, f"{monday(now)}") and (here.weekday() > 0 or here.hour >= 4)


# ---------------------------------------------------------------- the leads

def decided(root: Path = ROOT) -> dict[str, dict]:
    """What a session has decided, in modules/<name>/hunts/decided.csv: id, decision (real, not real, unclear), who, url, day. Each one is a new case for the answer key."""
    return {r["id"]: r for f in sorted(root.glob("modules/*/hunts/decided.csv")) for r in csv.DictReader(f.open(encoding="utf8"))}


def safe(text: str, most=400) -> str:
    """Words that did not come from this code, for a public page: no link, no name that calls somebody, no number that GitHub turns into a link."""
    text = re.sub(r"https?://\S+", "(link)", re.sub(r"\s+", " ", text))
    text = re.sub(r"[<>\[\]`|*_\\]", "", text).replace("@", "(a)")
    text = re.sub(r"#(\d)", r"nº \1", text)
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + "…"


def plain(words: str) -> str:
    """The names of the sessions, for somebody who does not know them."""
    words = words.replace("o sim do dono", "o seu sim")
    return re.sub(r"\bdono\b", "você", re.sub(r"\bluz-[0-5]\b", lambda m: f"a sessão de {SESSIONS[m[0]]}", words))


def names(root: Path, file: str) -> dict[str, str]:
    """Each finding with its name in a README."""
    path = root / file
    return {m[2]: m[1] for m in re.finditer(r"^\| (.+?) \| .*\(claims/([\w-]+)\.yaml\)", path.read_text("utf8") if path.is_file() else "", re.M)}


def second(lead: dict) -> str:
    a = lead.get("again")
    return "none" if not a else "failed" if "failed" in a else "still" if a["passes"] else "gone"


def queue(state: Path, now: dt.datetime, root: Path = ROOT) -> tuple[list[dict], list[dict]]:
    """(the leads that wait for a session, the known asteroids that the owner has not seen yet). A lead leaves when a session decides, or, after it was shown once, when the second measure did not find it."""
    done, past = decided(root), weeks(state)
    shown = {i for w in past for i in (*w.get("leads", []), *w.get("known", []))}
    told = {i: x for w in past for i, x in w.get("opinions", {}).items() if any(not x.get(m, {}).get("why_not", True) for m in ("sonnet", "opus"))}
    leads, known = [], []
    for f in sorted(state.glob("searches/*/*.json")):
        s = load(f, {})
        about = {"project": f.stem, "day": f.parent.name, "rule": s.get("rule"), "days": (now.astimezone(BRASILIA).date() - dt.date.fromisoformat(f.parent.name)).days}
        for x in s.get("leads", []):
            word = second(x)
            if x["id"] in done or (word == "gone" and x["id"] in shown):
                continue
            leads.append({"id": x["id"], **about, "lead": {k: x[k] for k in ("id", "what", "numbers", "links")}, "again": x.get("again"), "second": word, "new": x["id"] not in shown, "told": told.get(x["id"]),
                          "ask": word == "still" and f.stem in OPINION and x["id"] not in told})
        known += [{"id": x["id"], **about, "what": x["what"], "links": x["links"]} for x in s.get("known", []) if x["id"] not in shown]
    return leads, known


# ---------------------------------------------------------------- the facts

def checks(pr: dict) -> str:
    states = {(c.get("conclusion") or c.get("state") or c.get("status") or "").upper() for c in pr.get("statusCheckRollup") or []}
    if states & {"FAILURE", "ERROR", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED"}:
        return "com teste vermelho"
    return "sem testes" if not states else "com os testes verdes" if states <= {"SUCCESS", "SKIPPED", "NEUTRAL"} else "com os testes rodando"


def since(when: str, now: dt.datetime) -> int:
    return (now.astimezone(BRASILIA).date() - dt.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(BRASILIA).date()).days


def of_github(hub: Path | None, now: dt.datetime) -> tuple[list[dict], list[str]]:
    """The proposals, the tests and the robots, from what `gh` left in a folder. A title goes only when the project wrote it."""
    out, lost = [], []
    prs, runs = (load(hub / f"{n}.json" if hub else None, None) for n in ("prs", "runs"))
    if prs is None or runs is None:
        lost.append("O GitHub não respondeu: faltam as propostas ou os testes.")
    for p in sorted(prs or [], key=lambda p: p["number"]):
        ours, body = p["author"]["login"] in OURS, p.get("body") or ""
        held = ours and bool(re.search(r"\*\*hold|^\W*hold\b|on hold|do not merge|não junte", body, re.I | re.M))
        whose = "de alguém de fora do projeto" if not ours else f"de {SESSIONS[m[0]]}" if (m := re.search(r"luz-[1-5]", p.get("headRefName") or "")) else "da montagem"
        fact = {"kind": "pr", "text": f"Proposta {p['number']}, {whose}, aberta {days(since(p['createdAt'], now))}, {checks(p)}{', ainda rascunho' if p.get('isDraft') else ''}{'. Pede para esperar' if held else ''}.", "links": [p["url"]], "yours": False}
        # only a proposal of the project may ask for the owner, with one line in Portuguese: "Precisa do dono: what | why it may go wrong | what happens with a yes"
        if ours and (m := re.search(r"^\W*Precisa do dono:\W*([^|\n]+)\|([^|\n]+)\|([^|\n]+)$", body.replace("\r", ""), re.M)):
            what, doubt, yes = (safe(x.strip(), 200) for x in m.groups())
            fact |= {"yours": True, "ask": {"title": "Uma proposta do projeto", "saw": what, "doubt": doubt, "yes": yes}}
        out.append(fact)
    week = [r for r in runs or [] if r["status"] == "completed" and since(r["createdAt"], now) <= 7 and r["conclusion"] != "cancelled"]
    for name in dict.fromkeys(r["workflowName"] for r in week):
        mine = sorted((r for r in week if r["workflowName"] == name), key=lambda r: r["createdAt"])
        bad = [r for r in mine if r["conclusion"] != "success"]
        if bad:
            now_ok = mine[-1]["conclusion"] == "success"
            out.append({"kind": "problem", "text": f"{ROBOTS.get(name, 'Um robô')}: falhou {len(bad)} de {len(mine)} vezes na semana. A última {'funcionou' if now_ok else 'também falhou'}.", "links": [bad[-1]["url"]], "yours": False})
    if runs is not None and not any(r["workflowName"] == "site" for r in week):
        lost.append("Nenhum teste da main terminou nesta semana.")
    return out, lost


def of_robot(state: Path, now: dt.datetime, root: Path = ROOT) -> tuple[list[dict], list[dict]]:
    """(what was searched in the week, with what is left to look at, and what went wrong)."""
    here = f"{REPO}/tree/daily"
    first = f"{now.astimezone(BRASILIA).date() - dt.timedelta(days=7)}"
    looked, wrong = [], []
    for p in SEARCHING:
        mine = [load(f, {}) for f in sorted(state.glob(f"searches/*/{p}.json")) if f.parent.name >= first]
        n = sum(s.get("looked", 0) for s in mine)
        if not mine:
            looked.append({"project": p, "days": 0, "left": coverage.line(p, state, root)})
            continue
        looked.append({"project": p, "days": len(mine), "looked": n, "of": mine[-1]["of"]["pt"], "leads": sum(len(s.get("leads", [])) for s in mine), "left": coverage.line(p, state, root)})
        down = [x for s in mine for x in s.get("left_out", []) if re.search(r"did not answer|not answer|is down", x["why"])]
        if down:
            wrong.append({"kind": "problem", "text": f"{NAMES[p]}: em {sum(x['n'] for x in down)} casos um site de dados não respondeu nesta semana, e eles não contam como procurados.", "links": [f"{here}/searches"], "yours": False})
    for p, x in load(state / "index.json", {}).get("projects", {}).items():
        if x.get("problem"):
            wrong.append({"kind": "problem", "text": f"{NAMES.get(p, 'A noite')}: a última coleta teve um problema. O motivo está no link.", "links": [f"{here}/index.json"], "yours": False})
        elif x.get("read") and since(x["read"], now) >= 2:
            wrong.append({"kind": "problem", "text": f"{NAMES.get(p, 'A noite')}: a última coleta foi {days(since(x['read'], now))}.", "links": [f"{here}/index.json"], "yours": False})
    return looked, wrong


def of_the_outbox(now: dt.datetime, root: Path = ROOT) -> list[dict]:
    out, called = [], names(root, "README.pt-BR.md")
    for m in outbox.messages(root):
        to = SAID.get(m["to"], m["to"])
        links, claims = [f"{REPO}/blob/main/{m['file']}"], m.get("claims") or []
        about = m.get("about") or (f"\"{called[claims[0]]}\"" if len(claims) == 1 and claims[0] in called else f"{len(claims)} dos nossos achados" if claims else "um achado")
        if m["state"] == "ready":
            out.append({"kind": "message", "text": f"Mensagem pronta para {to}, sobre {about}.", "links": links, "yours": True,
                        "ask": {"title": f"Mensagem para {to}", "saw": f"Está pronta. É sobre {about}.", "doubt": m.get("doubt") or "O que pode estar errado está escrito na própria mensagem.",
                                "yes": "uma sessão relê cada linha no dia, e você envia com a sua conta."}})
        elif m["state"] in outbox.GONE:
            word = {"sent": "sem resposta ainda", "answered": "respondida, e ainda sem a correção", "corrected": "e o catálogo já corrigiu uma parte"}[m["state"]]
            out.append({"kind": "outside", "text": f"{to}, sobre {about}: enviada {days((now.astimezone(BRASILIA).date() - dt.date.fromisoformat(m['sent'])).days)}, {word}.", "links": links, "yours": False})
        else:
            who = m.get("depends", "")
            who = f"você, quando der: {who.removeprefix('dono: ')}. Este aviso só lembra, e não pede" if who.startswith("dono: ") else plain(who)
            out.append({"kind": "waiting", "text": f"Para {to}, sobre {about}. Falta: {plain(m.get('missing') or '')}. Agora depende de {who}.", "links": links, "yours": False})
    return out


def of_sources(lines: list[dict] | None, root: Path = ROOT) -> tuple[list[dict], str, list[str]]:
    """(what changed in the sources behind our findings, one line about the rest, what is missing), from tools/reread/reread.py. Only a session changes a finding."""
    if lines is None:
        return [], "", ["Os nossos achados não foram relidos nesta semana: o programa parou."]
    called, done, out = names(root, "README.pt-BR.md"), decided(root), []
    for x in lines:
        for c in x.get("changes", []):
            if c["id"] not in done:
                name = called.get(x["claim"], x["claim"])
                out.append({"kind": "source", "text": f"{name}. {safe(c['text'])}", "links": [x["url"]], "yours": True, "lead": c["id"],
                            "ask": {"title": f"Um achado nosso: {name}", "saw": safe(c["text"]), "doubt": "Pode ser só um relato novo, sem peso. Ninguém conferiu ainda.", "yes": "uma sessão relê a fonte e corrige ou retira o achado. Nada é enviado. **Se não:** o aviso não repete isto."}})
    down = [f"{called.get(x['claim'], x['claim'])} ({x['source']})" for x in lines if x["answer"] == "no"]
    asked = len({x["claim"] for x in lines})
    return out, f"{asked} achados, em {', '.join(sorted({x['source'] for x in lines}))}. {'Nada mudou' if not out else 'Mudou: ' + str(len(out))}{' no que respondeu' if down else ''}.", [f"Uma fonte não respondeu, e estes achados não foram relidos: {', '.join(down)}."] * bool(down)


KEY = {"batch": "answer-key", "what": "o gabarito de 29/12/2026, 20 casos", "at": "2026-12-29T17:00Z", "dollars": 4.80, "worst": False}  # paid before there was a book


def of_drafts(state: Path, hub: Path | None, now: dt.datetime) -> list[dict]:
    """The drafts of a version that the owner has not published yet. draft.py leaves the draft, and a line in the state."""
    out = {r["tagName"] for r in load(hub / "releases.json" if hub else None, []) if not r["isDraft"]}
    return [{"kind": "message", "text": f"A versão {d['tag']} está em rascunho, {days(since(d['at'], now))}.", "links": [f"{REPO}/releases"], "yours": True,
             "ask": {"title": f"A versão {d['tag']}, para o Zenodo", "saw": f"O rascunho está pronto, {days(since(d['at'], now))}.", "doubt": "Depois de publicada, ela não muda mais.", "yes": "abra o link, leia e clique em Publish. Só você publica."}}
            for d in (load(f, {}) for f in sorted(state.glob("drafts/*.json"))) if d["tag"] not in out]


def spent(state: Path, month: str) -> list[dict]:
    return [KEY] * (month == KEY["at"][:7]) + [load(f, {}) for f in sorted(state.glob(f"spent/{month}/*.json"))]


def dollars(x: float) -> str:
    return f"US$ {x:.2f}".replace(".", ",")


def of_lead(x: dict) -> dict:
    """The fact of one lead. It asks for the owner when it is still there, or when a week has passed and it could not be measured again."""
    said, test = re.subn(r"^TESTE\. ", "", x["lead"]["what"]["pt"])
    name = ((x["again"] or {}).get("about") or [""])[0]
    where = WHAT[x["project"]]
    title = f"{'TESTE: ' if test else ''}{name + ', ' + where if name else where[0].upper() + where[1:]}"  # a lead that was not measured again has no name yet
    failed = (x["again"] or {}).get("failed", "")
    down = f": sem resposta de {m[1]}" if (m := re.search(r"did not answer: ([^;:]+)", failed)) else ""
    word = {"still": "Medimos duas vezes, e continua lá.", "gone": "Na segunda medida, não apareceu mais.", "failed": f"A segunda medida não deu certo{down}.", "none": "Ainda sem segunda medida."}[x["second"]]
    fact = {"kind": "lead", "text": f"{title}. {said} {word}", "links": x["lead"]["links"] or [f"{REPO}/blob/main/{x['rule']}"], "numbers": x["lead"]["numbers"], "yours": False, "lead": x["id"]}
    if x["second"] == "still" or x["second"] != "gone" and not x["new"]:
        fact |= {"yours": True, "ask": {"title": title, "saw": f"{said} {word}", "doubt": DOUBT[x["project"]], "yes": "uma sessão confere com quatro testes. Nada é enviado. **Se não:** ela sai da fila."}}
    return fact


def facts(state: Path, hub: Path | None, now: dt.datetime, trial=False, root: Path = ROOT) -> dict:
    """Everything that the notice and the reviewer may speak of. Code writes each sentence."""
    leads, known = queue(state, now, root)
    github, lost = of_github(hub, now)
    sources, again, silent = of_sources(load(hub / "reread.json" if hub else None, None), root)
    looked, wrong = of_robot(state, now, root)
    month = f"{now:%Y-%m}"
    bill = spent(state, month)
    money = {"kind": "money", "text": f"A API da Claude gastou {dollars(sum(b['dollars'] for b in bill))} neste mês, de {dollars(CAP)}.", "links": [f"{REPO}/blob/main/docs/rhythm.md"], "yours": False}
    every = [{"id": f"F{n}", **f} for n, f in enumerate([*map(of_lead, leads), *sources, *of_the_outbox(now, root), *of_drafts(state, hub, now), *github, *wrong, money], 1)]
    return {"week": f"{monday(now)}", "at": f"{now:%Y-%m-%dT%H:%MZ}", "month": month, "trial": trial, "leads": leads, "known": known, "looked": looked, "sources": coverage.turned_on(f"{now.astimezone(BRASILIA).date() - dt.timedelta(days=7)}", root), "again": again, "lost": [*lost, *silent], "spent": bill, "new_cases": len(decided(root)), "facts": every}


# ---------------------------------------------------------------- the notice

def brief(a: dict) -> str:
    """The one sentence of a model for the owner, or its first reason without a code and without English. Or nothing."""
    said = a.get("said") or {}
    return safe(next((w for w in (said.get("short") or "", *(r["pt"] for r in said.get("reasons") or [])) if w and not check.foreign(w)), ""), 220)


def opinion(x: dict, said: dict | None) -> tuple[str, str]:
    """(why the lead may be wrong, what the AI thought of it), one short line each."""
    doubt, said = DOUBT[x["project"]], said or x["told"]
    if x["project"] not in OPINION:
        return doubt, "ainda não olha este projeto."
    if not said or "sonnet" not in said:
        return doubt, f"não opinou{': ' + said['why_not'] if said else ''}."
    one, two = said["sonnet"], said.get("opus") or {}
    if one["why_not"]:
        # what the code says of an answer that it threw out is in English, and full of names of fields
        return doubt, "a resposta dela não passou na conferência do código." if "said" in one or one["why_not"].startswith("the answer") else f"não opinou: {safe(one['why_not'], 120)}."
    if one["verdict"] != "falls":
        return doubt, f"{'não achou erro nosso' if one['verdict'] == 'stands' else 'não soube dizer'}. {brief(one)}"
    if not two or two["why_not"]:
        return brief(one) or doubt, "a primeira acha que cai, e a segunda não respondeu."
    if two["verdict"] == "falls":
        why = brief(two) or brief(one)
        return why or doubt, f"as duas acham que cai{', pelo motivo acima' if why else ''}. **Sugestão: não.**"
    return brief(one) or doubt, f"a primeira acha que cai, e a segunda não. {brief(two)}"


def notice(f: dict, answers: dict | None) -> str:
    """At the top, only what asks for an answer, with four short lines each. Everything else is closed, behind one line."""
    a = answers or {}
    opinions, review, bill = a.get("opinions", {}), a.get("review") or {}, a.get("bill", [])
    by = lambda *kinds: [x for x in f["facts"] if x["kind"] in kinds and not x["yours"]]  # noqa: E731
    leads = {x["id"]: x for x in f["leads"]}
    says = {x["fact"]: f"**Revisor:** {SAY[x['say']]}. {safe(x['why'], 220)}" for x in review.get("items", [])}
    see = lambda x: "".join(f" [ver]({u})" if len(x["links"]) == 1 else f" [{n}]({u})" for n, u in enumerate(x["links"], 1))  # noqa: E731
    asks, top = [x for x in f["facts"] if x["yours"]], []
    for n, x in enumerate(asks, 1):
        q = x["ask"]
        doubt, ai = opinion(leads[x["lead"]], opinions.get(x["lead"])) if x["kind"] == "lead" else (q["doubt"], "")
        ai = ai or "não olha este item. É só código." * (x["kind"] == "source")
        third = " ".join(filter(None, (f"**A IA:** {ai}" if ai else "", says.get(x["id"], "" if ai else "**Revisor:** nada a dizer."))))
        top += [f"### {n}. {q['title']}", "", f"- **Vimos:** {q['saw']}{see(x)}", f"- **Pode estar errado:** {doubt}", f"- {third}", f"- **Se sim:** {q['yes']}", ""]
    line = lambda x: f"- {x['text']}{see(x)}" + (f" {says[x['id']]}" if x["id"] in says else "")  # noqa: E731
    week = lambda x: f"{x['looked']} {x['of']}" if x["days"] else "sem busca"  # noqa: E731
    searched = [f"- {NAMES[x['project']]}: {week(x)}. {x['left']}".rstrip() for x in f["looked"]]
    searched += [f"- {f['sources']}"] * bool(f.get("sources"))
    searched.append(f"- O que cada um olha, o que não olha e por quê: [a página inteira]({REPO}/blob/main/docs/coverage.md).")
    missing = [*f["lost"], *dict.fromkeys(a.get("problems", []))]
    if answers is None:
        missing.append("A parte da IA não terminou: a semana ficou sem a opinião e sem o revisor.")
    elif review.get("failed"):
        missing.append(f"O revisor não falou nesta semana: {safe(review['failed'], 160)}.")
    if n := sum(1 for x in opinions.values() if "sonnet" not in x or x["sonnet"]["why_not"]):
        missing.append(f"{n} {'pista ficou' if n == 1 else 'pistas ficaram'} sem opinião da IA. {'Ela entra' if n == 1 else 'Elas entram'} de novo na semana que vem.")
    if no := review.get("refused"):
        missing.append(f"O código recusou {len(no)} {'linha' if len(no) == 1 else 'linhas'} do revisor: {'; '.join(safe(x['refused'], 120) for x in no)}.")
    before, now = sum(b["dollars"] for b in f["spent"]), sum(b["dollars"] for b in bill)
    guess = " (no pior caso: o lote não fechou)" if any(b["worst"] for b in bill) else ""
    wrong = [*(line(x) for x in by("problem")), *(f"- {m}" for m in missing)]
    quiet, mail, prs = [line(x) for x in by("lead")], [line(x) for x in by("outside", "waiting")], [line(x) for x in by("pr")]
    known = [f"- {x['what']['pt']}{see(x)}" for x in f["known"]]
    parts = [("Pistas que ainda não pedem resposta", quiet), ("Asteroides conhecidos, vistos em foto mais antiga", known), ("Procurado na semana, e o que falta", searched), ("Achados relidos na fonte", [f"- {f['again']}"] * bool(f.get("again"))), ("Mensagens à espera", mail),
             ("Propostas abertas", prs), ("Problemas", wrong), ("Gasto com a IA", [f"- {dollars(now)} nesta semana{guess}, e {dollars(before + now)} no mês, de {dollars(CAP)}."])]
    many = lambda n, one, more: f"{n} {one if n == 1 else more}"  # noqa: E731
    short = [many(len(quiet), "pista esperando", "pistas esperando")] * bool(quiet) + [many(len(known), "asteroide conhecido", "asteroides conhecidos")] * bool(known)
    short += [many(len(mail), "mensagem à espera", "mensagens à espera"), many(len(prs), "proposta", "propostas"), many(len(wrong), "problema", "problemas")]
    say = f"**{many(len(asks), 'item pede', 'itens pedem')} a sua resposta.** Copie, responda pelos números e cole na sessão {WHERE}, por exemplo: \"1 não\". Nenhum programa lê comentário aqui no GitHub. Sem resposta, nada sai e nada muda." if asks else "**Nada pede a sua resposta nesta semana.**"
    head = ["# TESTE. Isto é um ensaio, e não um aviso de verdade", ""] if f["trial"] else []
    ids = [f"<!-- {n}: {x.get('lead') or x['links'][0]} -->" for n, x in enumerate(asks, 1)]  # for the session that reads the answer. It does not show
    return "\n".join([*head, f"## A semana do Old Light, de {day(f['week'])}", "", say, "", *top, "<details>", f"<summary>Ver detalhes: {', '.join(short)} e {dollars(now)} nesta semana</summary>",
                      *(x for name, lines in parts if lines for x in ("", f"**{name}**", "", *lines)), "", "</details>", *ids]) + "\n"


def title(f: dict) -> str:
    return f"{'TESTE. ' if f['trial'] else ''}A semana do Old Light, {day(f['week'])}"


# ---------------------------------------------------------------- after the notice

def keep(state: Path, f: dict, answers: dict | None, address: str | None) -> list[str]:
    """Writes down what was spent, always, and the week, when it was not a trial. No file of the searches is touched."""
    a, out = answers or {}, []

    def save(path: Path, value) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
        out.append(path.relative_to(state).as_posix())

    for b in a.get("bill", []):
        path = state / "spent" / b["at"][:7] / f"{re.sub(r'[^A-Za-z0-9_-]', '', b['batch'])}.json"
        if load(path, {"worst": True})["worst"]:  # a line that is already closed stays as it is
            save(path, b)
    if not f["trial"] and not is_out(state, f["week"]):  # a run that was stuck, and woke up after the notice, writes only what it spent
        short = lambda x: {k: ({"verdict": v["verdict"], "why_not": v["why_not"], "said": v.get("said")} if k in ("sonnet", "opus") else v) for k, v in x.items()}  # noqa: E731
        save(state / "week" / f"{f['week']}.json", {"week": f["week"], "at": f["at"], "notice": address, "leads": [x["id"] for x in f["leads"]], "asked": {str(n): x.get("lead") or x["links"][0] for n, x in enumerate([x for x in f["facts"] if x["yours"]], 1)}, "known": [x["id"] for x in f["known"]],
                                                    "opinions": {i: short(x) for i, x in a.get("opinions", {}).items()}, "review": a.get("review"), "problems": [*f["lost"], *a.get("problems", [])], "dollars": round(sum(b["dollars"] for b in a.get("bill", [])), 4)})
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("on", "due", "out", "facts", "notice", "keep", "title", "drafted"))
    for name in ("state", "hub", "out", "facts", "answers", "runs"):
        p.add_argument(f"--{name}", type=Path)
    p.add_argument("--notice")
    p.add_argument("--tag")
    p.add_argument("--me", type=int, default=0)
    p.add_argument("--trial", action="store_true")
    p.add_argument("--now", type=dt.datetime.fromisoformat, default=dt.datetime.now(dt.UTC))
    a = p.parse_args()
    if a.step == "on":
        print("yes" if ON else "no")
    elif a.step == "due":
        print(f"go={'yes' if due(a.state, a.now) and not (a.runs and on_its_way(load(a.runs, None), a.me, a.now)) else 'no'}")
    elif a.step == "out":
        print("yes" if is_out(a.state, load(a.facts, {})["week"]) else "no")
    elif a.step == "facts":
        f = facts(a.state, a.hub, a.now, a.trial)
        a.out.write_text(json.dumps(f, ensure_ascii=False, indent=1) + "\n", "utf8", newline="\n")
        print(f"{len(f['leads'])} leads, {sum(x['ask'] for x in f['leads'])} for the AI, {len(f['facts'])} facts, US$ {sum(b['dollars'] for b in f['spent']):.2f} spent in {f['month']}")
    elif a.step == "drafted":
        (a.state / "drafts").mkdir(exist_ok=True)
        (a.state / "drafts" / f"{re.fullmatch(r'v[0-9.]+', a.tag)[0]}.json").write_text(json.dumps({"tag": a.tag, "at": f"{a.now:%Y-%m-%dT%H:%MZ}", "address": a.notice}) + "\n", "utf8")
    elif a.step == "title":
        print(title(load(a.facts, {})))
    elif a.step == "notice":
        a.out.write_text(notice(load(a.facts, {}), load(a.answers, None)), "utf8", newline="\n")
    else:
        print("\n".join(keep(a.state, load(a.facts, {}), load(a.answers, None), a.notice)) or "nothing to write")
    return 0


if __name__ == "__main__":
    sys.exit(main())
