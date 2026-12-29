"""The week, without the AI: the facts that code gathers, the one notice of Monday, and what is written down after it. The rule is in docs/rhythm.md.

    python week.py due     --state <branch daily>                                   prints go=yes when the notice of this week is still owed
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
import outbox  # noqa: E402

ON = False  # the weekly hour. Only with the owner's yes: docs/rhythm.md says what else changes with it
CAP = 10.0  # dollars in one month
REPO = "https://github.com/klucilla/old-light"
OURS = {"klucilla", "app/dependabot", "dependabot[bot]", "github-actions[bot]", "app/github-actions"}  # whose words may go to the reviewer and to the notice
BRASILIA = dt.timezone(dt.timedelta(hours=-3))
NAMES = {"planets": "Planetas", "witness": "Testemunha", "stars": "Estrelas", "asteroids": "Asteroides", "worlds": "Mundos"}
SEARCHING = ("planets", "witness", "stars", "asteroids", "worlds")
OPINION = {"planets", "witness", "stars"}  # the projects whose leads have a written meaning in tools/check/check.py: MEANS
SAY = {"approve": "aprovar", "do_not_approve": "não aprovar", "ask": "perguntar"}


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


def due(state: Path, now: dt.datetime) -> bool:
    """From four in the morning of Monday, in Brasilia, until the notice goes out. The clock ticks every three hours, and the notice waits for nine.
    A Monday that failed is tried again on the next days, but the first notice of all is on a Monday, whatever the day on which the hour is turned on."""
    here = now.astimezone(BRASILIA)
    if here.weekday() > 0 and not any((state / "week").glob("*.json")):
        return False
    return ON and not (state / "week" / f"{monday(now)}.json").is_file() and (here.weekday() > 0 or here.hour >= 4)


# ---------------------------------------------------------------- the leads

def decided(root: Path = ROOT) -> dict[str, dict]:
    """What a session has decided, in modules/<name>/hunts/decided.csv: id, decision (real, not real, unclear), who, url, day. Each one is a new case for the answer key."""
    return {r["id"]: r for f in sorted(root.glob("modules/*/hunts/decided.csv")) for r in csv.DictReader(f.open(encoding="utf8"))}


def second(lead: dict) -> str:
    a = lead.get("again")
    return "none" if not a else "failed" if "failed" in a else "still" if a["passes"] else "gone"


def queue(state: Path, now: dt.datetime, root: Path = ROOT) -> tuple[list[dict], list[dict]]:
    """(the leads that wait for a session, the known asteroids that the owner has not seen yet). A lead leaves when a session decides, or, after it was shown once, when the second measure did not find it."""
    done, past = decided(root), weeks(state)
    shown = {i for w in past for i in (*w.get("leads", []), *w.get("known", []))}
    asked = {i for w in past for i, x in w.get("opinions", {}).items() if any(not x.get(m, {}).get("why_not", True) for m in ("sonnet", "opus"))}
    leads, known = [], []
    for f in sorted(state.glob("searches/*/*.json")):
        s = load(f, {})
        about = {"project": f.stem, "day": f.parent.name, "rule": s.get("rule"), "days": (now.astimezone(BRASILIA).date() - dt.date.fromisoformat(f.parent.name)).days}
        for x in s.get("leads", []):
            word = second(x)
            if x["id"] in done or (word == "gone" and x["id"] in shown):
                continue
            leads.append({"id": x["id"], **about, "lead": {k: x[k] for k in ("id", "what", "numbers", "links")}, "again": x.get("again"), "second": word, "new": x["id"] not in shown,
                          "ask": word == "still" and f.stem in OPINION and x["id"] not in asked})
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
        ours = p["author"]["login"] in OURS
        held = ours and bool(re.search(r"\*\*hold|^\W*hold\b|on hold|do not merge|não junte", p.get("body") or "", re.I | re.M))
        words = [f"Proposta {p['number']}" + (f", \"{p['title']}\"," if ours else ", de alguém de fora do projeto (o título não aparece aqui),"), f"aberta {days(since(p['createdAt'], now))}, {checks(p)}"]
        out.append({"kind": "pr", "text": " ".join(words) + (", ainda rascunho" if p.get("isDraft") else "") + (". O próprio texto dela pede para esperar" if held else "") + ".", "links": [p["url"]], "yours": not p.get("isDraft") and not held and (not ours or checks(p) == "com os testes verdes")})
    week = [r for r in runs or [] if r["status"] == "completed" and since(r["createdAt"], now) <= 7 and r["conclusion"] != "cancelled"]
    for name in dict.fromkeys(r["workflowName"] for r in week):
        mine = sorted((r for r in week if r["workflowName"] == name), key=lambda r: r["createdAt"])
        bad = [r for r in mine if r["conclusion"] != "success"]
        if bad:
            now_ok = mine[-1]["conclusion"] == "success"
            out.append({"kind": "problem", "text": f"O robô \"{name}\" falhou {len(bad)} de {len(mine)} vezes na semana. A última rodada {'funcionou' if now_ok else 'também falhou'}.", "links": [bad[-1]["url"]], "yours": not now_ok})
    if runs is not None and not any(r["workflowName"] == "site" for r in week):
        lost.append("Nenhum teste da main terminou nesta semana.")
    return out, lost


def of_robot(state: Path, now: dt.datetime) -> tuple[list[dict], list[dict]]:
    """(what was searched in the week, what went wrong)."""
    here = f"{REPO}/tree/daily"
    first = f"{now.astimezone(BRASILIA).date() - dt.timedelta(days=7)}"
    looked, wrong = [], []
    for p in SEARCHING:
        mine = [load(f, {}) for f in sorted(state.glob(f"searches/*/{p}.json")) if f.parent.name >= first]
        n = sum(s.get("looked", 0) for s in mine)
        if not mine:
            looked.append({"project": p, "days": 0})
            continue
        looked.append({"project": p, "days": len(mine), "looked": n, "of": mine[-1]["of"]["pt"], "leads": sum(len(s.get("leads", [])) for s in mine)})
        down = [x for s in mine for x in s.get("left_out", []) if re.search(r"did not answer|not answer|is down", x["why"])]
        if down:
            wrong.append({"kind": "problem", "text": f"{NAMES[p]}: em {sum(x['n'] for x in down)} casos um site de dados não respondeu nesta semana, e eles não contam como procurados.", "links": [f"{here}/searches"], "yours": False})
    for p, x in load(state / "index.json", {}).get("projects", {}).items():
        if x.get("problem"):
            wrong.append({"kind": "problem", "text": f"{NAMES.get(p, 'A noite')}: a última coleta teve um problema: {x['problem'][:200]}", "links": [f"{here}/index.json"], "yours": False})
        elif x.get("read") and since(x["read"], now) >= 2:
            wrong.append({"kind": "problem", "text": f"{NAMES.get(p, 'A noite')}: a última coleta foi {days(since(x['read'], now))}.", "links": [f"{here}/index.json"], "yours": False})
    return looked, wrong


def of_the_outbox(now: dt.datetime, root: Path = ROOT) -> list[dict]:
    out = []
    for m in outbox.messages(root):
        links = [f"{REPO}/blob/main/{m['file']}"]
        if m["state"] == "ready":
            out.append({"kind": "message", "text": f"Mensagem pronta para {m['to']}: \"{m['title']}\". Só sai com o sim do dono, e é ele quem envia.", "links": links, "yours": True})
        elif m["state"] in outbox.GONE:
            word = {"sent": "sem resposta ainda", "answered": "respondida, e ainda sem correção", "corrected": "o catálogo já corrigiu uma parte"}[m["state"]]
            out.append({"kind": "outside", "text": f"{m['to']}: a mensagem \"{Path(m['file']).stem}\" saiu {days((now.astimezone(BRASILIA).date() - dt.date.fromisoformat(m['sent'])).days)}, {word}.", "links": links, "yours": False})
        else:
            who = m.get("depends", "")
            who = f"você: {who.removeprefix('dono: ')}, quando der. Este aviso só lembra, e não pede" if who.startswith("dono: ") else who
            out.append({"kind": "waiting", "text": f"Mensagem para {m['to']}, \"{Path(m['file']).stem}\", ainda não pronta. Falta: {m.get('missing')}. Depende de {who}.", "links": links, "yours": False})
    return out


KEY = {"batch": "answer-key", "what": "o gabarito de 29/12/2026, 20 casos", "at": "2026-12-29T17:00Z", "dollars": 4.80, "worst": False}  # paid before there was a book


def of_drafts(state: Path, hub: Path | None, now: dt.datetime) -> list[dict]:
    """The drafts of a version that the owner has not published yet. draft.py leaves the draft, and a line in the state."""
    out = {r["tagName"] for r in load(hub / "releases.json" if hub else None, []) if not r["isDraft"]}
    return [{"kind": "message", "text": f"A versão {d['tag']} está em rascunho, {days(since(d['at'], now))}. Quem publica é o dono, e só então o Zenodo a guarda para sempre.", "links": [f"{REPO}/releases"], "yours": True}
            for d in (load(f, {}) for f in sorted(state.glob("drafts/*.json"))) if d["tag"] not in out]


def spent(state: Path, month: str) -> list[dict]:
    return [KEY] * (month == KEY["at"][:7]) + [load(f, {}) for f in sorted(state.glob(f"spent/{month}/*.json"))]


def dollars(x: float) -> str:
    return f"US$ {x:.2f}".replace(".", ",")


def of_lead(x: dict) -> str:
    word = {"still": "medida de novo no mesmo dia, ela continua lá", "gone": "medida de novo, ela não apareceu mais", "failed": f"a segunda medida não deu certo: {(x['again'] or {}).get('failed', '').replace('did not answer:', 'sem resposta de')}", "none": "ainda sem segunda medida"}[x["second"]]
    return f"Pista automática \"{x['id']}\", de {NAMES[x['project']]}, {days(x['days'])}: {x['lead']['what']['pt']} {word[0].upper()}{word[1:]}."


def facts(state: Path, hub: Path | None, now: dt.datetime, trial=False, root: Path = ROOT) -> dict:
    """Everything that the notice and the reviewer may speak of. Code writes each sentence."""
    leads, known = queue(state, now, root)
    github, lost = of_github(hub, now)
    looked, wrong = of_robot(state, now)
    month = f"{now:%Y-%m}"
    bill = spent(state, month)
    of_leads = [{"kind": "lead", "text": of_lead(x), "links": x["lead"]["links"] or [f"{REPO}/blob/main/{x['rule']}"], "numbers": x["lead"]["numbers"], "yours": x["second"] == "still" or x["second"] != "gone" and not x["new"], "lead": x["id"]} for x in leads]
    money = {"kind": "money", "text": f"A API da Claude gastou {dollars(sum(b['dollars'] for b in bill))} neste mês, de {dollars(CAP)}.", "links": [f"{REPO}/blob/main/docs/rhythm.md"], "yours": False}
    every = [{"id": f"F{n}", **f} for n, f in enumerate([*of_leads, *of_the_outbox(now, root), *of_drafts(state, hub, now), *github, *wrong, money], 1)]
    return {"week": f"{monday(now)}", "at": f"{now:%Y-%m-%dT%H:%MZ}", "month": month, "trial": trial, "leads": leads, "known": known, "looked": looked, "lost": lost, "spent": bill, "new_cases": len(decided(root)), "facts": every}


# ---------------------------------------------------------------- the notice

def safe(text: str, most=400) -> str:
    """Words of a model, for a public page: no link, no name that calls somebody, no number that GitHub turns into a link."""
    text = re.sub(r"https?://\S+", "(link)", re.sub(r"\s+", " ", text))
    text = re.sub(r"[<>\[\]`|*_\\]", "", text).replace("@", "(a)")
    text = re.sub(r"#(\d)", r"nº \1", text)
    return text if len(text) <= most else text[:most].rsplit(" ", 1)[0] + "…"


VERDICT = {"falls": "acha que cai", "stands": "procurou e não derrubou", "cannot_tell": "não soube dizer"}


def opinion(x: dict, said: dict | None) -> list[str]:
    if not said:
        if x["second"] != "still":
            return []
        return ["Opinião da IA: " + ("já dada em uma semana anterior." if x["project"] in OPINION and not x["ask"] else "não houve nesta semana." if x["project"] in OPINION else "este projeto ainda não tem.")]
    if "sonnet" not in said:
        return [f"Opinião da IA: não houve, {said.get('why_not')}."]
    out = []
    for model, name in (("sonnet", "Sonnet"), ("opus", "Opus, sem saber que o Sonnet olhou")):
        if a := said.get(model):
            if a["why_not"]:
                out.append(f"{name}: sem opinião. O código não aceitou a resposta, ou ela não veio: {safe(a['why_not'], 160)}.")
                continue
            number = a["said"].get("number")
            why = " ".join(safe(r["pt"], 300) for r in a["said"]["reasons"][:2])
            out.append(f"{name}: **{VERDICT[a['verdict']]}**." + (f" Número que parece errado: {safe(number, 120)}." if number else "") + (f" {why}" if why else "") + (f" Faltou: {safe(a['said']['missing'], 200)}" if a["verdict"] == "cannot_tell" and a["said"].get("missing") else ""))
    if said.get("missing"):
        out.append(f"Artigos que não deu para ler: {len(said['missing'])}.")
    return out


def notice(f: dict, answers: dict | None) -> str:
    """One text, with one count from the first line to the last, so that the owner can answer with numbers."""
    count, place = 0, {}
    a = answers or {}
    opinions, review, bill = a.get("opinions", {}), a.get("review"), a.get("bill", [])

    def item(text: str, *more: str, links=(), fact=None) -> list[str]:
        nonlocal count
        count += 1
        if fact:
            place[fact] = count
        refs = " ".join(f"[{n}]({u})" for n, u in enumerate(links, 1)) if len(links) > 1 else f"[ver]({links[0]})" if links else ""
        return [f"{count}. {text} {refs}".rstrip(), *(f"   - {m}" for m in more)]

    by = lambda *kinds: [x for x in f["facts"] if x["kind"] in kinds]  # noqa: E731
    leads = {x["id"]: x for x in f["leads"]}
    parts = []
    new = [x for x in by("lead") if leads[x["lead"]]["new"]]
    old = [x for x in by("lead") if not leads[x["lead"]]["new"]]
    show = lambda x: item(x["text"], *opinion(leads[x["lead"]], opinions.get(x["lead"])), *(["Para dar o passo seguinte, responda sim: uma sessão confere com os quatro testes."] if x["yours"] else ["Ela sai da fila."] if leads[x["lead"]]["second"] == "gone" else ["O robô mede de novo amanhã. Se ela continuar sem segunda medida, o próximo aviso pergunta."]), links=x["links"], fact=x["id"])  # noqa: E731
    searched = [f"{NAMES[x['project']]}: {x['looked']} {x['of']}" for x in f["looked"] if x["days"]]
    silent = [NAMES[x["project"]] for x in f["looked"] if not x["days"]]
    parts.append(("Pistas", [line for x in new for line in show(x)] or ["Nenhuma pista nova nesta semana."]))
    if old:
        parts.append(("Pistas de outras semanas, ainda sem decisão", [line for x in old for line in show(x)]))
    parts.append(("Procurado na semana", [f"{'; '.join(searched)}." if searched else "Nada foi procurado.", *([f"Sem busca nesta semana: {', '.join(silent)}."] if silent else [])]))
    parts.append(("Asteroides conhecidos, vistos em foto mais antiga", [line for x in f["known"] for line in item(x["what"]["pt"], links=x["links"])] or ["Nenhum nesta semana."]))
    ready = by("message")
    parts.append(("Prontas, e só saem com o seu sim", [line for x in ready for line in item(x["text"], links=x["links"], fact=x["id"])] or ["Nenhuma."]))
    parts.append(("Propostas abertas no GitHub", [line for x in by("pr") for line in item(x["text"], links=x["links"], fact=x["id"])] or ["Nenhuma."]))
    parts.append(("À espera de resposta de fora", [line for x in by("outside") for line in item(x["text"], links=x["links"], fact=x["id"])] or ["Nada."]))
    waiting = by("waiting")
    if waiting:
        parts.append(("Mensagens que ainda esperam outra coisa", [line for x in waiting for line in item(x["text"], links=x["links"], fact=x["id"])]))
    wrong = [line for x in by("problem") for line in item(x["text"], links=x["links"], fact=x["id"])]
    missing = [*f["lost"], *a.get("problems", [])]
    if answers is None:
        missing.append("A parte da IA não terminou: a semana ficou sem a opinião e sem o revisor.")
    elif review and review.get("failed"):
        missing.append(f"O revisor não falou nesta semana: {safe(review['failed'], 160)}.")
    if n := sum(1 for x in opinions.values() if "sonnet" not in x or x["sonnet"]["why_not"]):
        missing.append(f"{n} {'pista ficou' if n == 1 else 'pistas ficaram'} sem opinião da IA. {'Ela entra' if n == 1 else 'Elas entram'} de novo na semana que vem.")
    parts.append(("O que faltou ou deu errado", [*wrong, *(line for m in missing for line in item(m))] or ["Nada."]))
    before, now = sum(b["dollars"] for b in f["spent"]), sum(b["dollars"] for b in bill)
    guess = any(b["worst"] for b in bill)
    parts.append(("Gasto", item(f"{dollars(now)} nesta semana{' (no pior caso: o lote não fechou)' if guess else ''}, e {dollars(before + now)} no mês, de {dollars(CAP)}.", fact=next(x["id"] for x in by("money")))))
    if review and (review["items"] or review["refused"]):
        # the reviewer is in the same batch as the opinion, so it has not read it
        blind = {x["id"] for x in by("lead") if any((opinions.get(x["lead"], {}).get(m) or {}).get("verdict") in ("falls", "stands") for m in ("sonnet", "opus"))}
        said = [line for x in review["items"] for line in item(f"Sobre o item {place[x['fact']]}: **{SAY[x['say']]}**. {safe(x['why'])}" + (f" Ele falou sem ver a opinião da IA que está no item {place[x['fact']]}." if x["fact"] in blind else ""), links=[x["link"]])]
        no = [f"O código recusou {len(review['refused'])} {'linha' if len(review['refused']) == 1 else 'linhas'} do revisor: {'; '.join(safe(x['refused'], 120) for x in review['refused'])}."] if review["refused"] else []
        parts.append(("O que o revisor diria (é uma IA, e não decide)", [*said, *no]))
    elif review and not review.get("failed"):
        parts.append(("O que o revisor diria (é uma IA, e não decide)", ["Nada a dizer nesta semana."]))
    yours = [place[x["id"]] for x in f["facts"] if x["yours"] and x["id"] in place]
    top = f"**Pedem a sua resposta: {', '.join(map(str, sorted(yours)))}.** Responda pelo número, por exemplo \"sim para {min(yours)}\". Sem resposta, nada sai e nada muda." if yours else "**Nada pede a sua resposta nesta semana.**"
    head = ["# TESTE. Isto é um ensaio, e não um aviso de verdade", "", "As pistas marcadas TESTE foram postas aqui de propósito. Elas não são achados e não contam em lugar nenhum.", ""] if f["trial"] else []
    return "\n".join([*head, f"## A semana do Old Light, de {day(f['week'])}", "", top, "", "Uma pista é automática: um programa achou, por uma regra escrita antes, e ninguém conferiu ainda.", *(line for title, lines in parts for line in ("", f"### {title}", "", *lines))]) + "\n"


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
    if not f["trial"]:
        short = lambda x: {k: ({"verdict": v["verdict"], "why_not": v["why_not"], "said": v.get("said")} if k in ("sonnet", "opus") else v) for k, v in x.items()}  # noqa: E731
        save(state / "week" / f"{f['week']}.json", {"week": f["week"], "at": f["at"], "notice": address, "leads": [x["id"] for x in f["leads"]], "known": [x["id"] for x in f["known"]],
                                                    "opinions": {i: short(x) for i, x in a.get("opinions", {}).items()}, "review": a.get("review"), "problems": [*f["lost"], *a.get("problems", [])], "dollars": round(sum(b["dollars"] for b in a.get("bill", [])), 4)})
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("step", choices=("on", "due", "facts", "notice", "keep", "title", "drafted"))
    for name in ("state", "hub", "out", "facts", "answers"):
        p.add_argument(f"--{name}", type=Path)
    p.add_argument("--notice")
    p.add_argument("--tag")
    p.add_argument("--trial", action="store_true")
    p.add_argument("--now", type=dt.datetime.fromisoformat, default=dt.datetime.now(dt.UTC))
    a = p.parse_args()
    if a.step == "on":
        print("yes" if ON else "no")
    elif a.step == "due":
        print(f"go={'yes' if due(a.state, a.now) else 'no'}")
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
