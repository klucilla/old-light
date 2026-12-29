"""The outbox: one line for each finding, with who should hear about it, where that stands, what is missing and who it depends on.

    python tools/outbox/outbox.py            writes docs/outbox.md again
    python tools/outbox/outbox.py --check    stops with 1 when the page is old, or when something is out of place
    python tools/outbox/outbox.py --notice   prints the notice for the owner, with the messages that are ready, numbered

Nobody types the page. It comes from claims/, from the first lines of the messages in modules/<name>/drafts/ and from the table of
findings in README.pt-BR.md. It is in Portuguese because the owner reads it and answers it. Nothing here sends anything.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
PAGE = ROOT / "docs" / "outbox.md"
STATES = ("checking", "ready", "sent", "answered", "corrected")
GONE = ("sent", "answered", "corrected")
# How every new message ends, by the owner's order of 29 December 2026: who he is, the site and the permanent address of the project.
END = ("Klauber Johanes Lucilla", "ORCID https://orcid.org/0009-0002-4519-5457", "https://oldlight.refute.science/", "https://doi.org/10.5281/zenodo.25760119")


def fields(text: str) -> dict[str, str]:
    """The first lines of a message, between the two `---`."""
    head = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    return {k: v.strip().strip("'\"") for k, v in re.findall(r"^(\w+): *(.*?) *(?:#.*)?$", head[1], re.M)} if head else {}


def messages(root: Path = ROOT) -> list[dict]:
    out = []
    for f in sorted(root.glob("modules/*/drafts/*.md")):
        head = fields(f.read_text("utf8"))
        if head:
            text = f.read_text("utf8")
            title = re.search(r"^# (.+)$", text, re.M)
            out.append({**head, "claims": re.findall(r"[\w-]+", head.get("claims", "")), "part": re.findall(r"[\w-]+", head.get("part", "")), "file": f.relative_to(root).as_posix(), "title": title[1].strip() if title else f.stem, "text": text})
    return out


def findings(root: Path = ROOT) -> list[dict]:
    names = {}
    for line in (root / "README.pt-BR.md").read_text("utf8").splitlines():
        found = re.match(r"\| (.+?) \| .*\(claims/([\w-]+)\.yaml\)", line)
        if found:
            names[found[2]] = found[1]
    out = []
    for f in sorted(root.glob("claims/[!_]*.yaml")):
        text = f.read_text("utf8")
        block = re.search(r"^confirmed_by:.*\n((?:[ -].*\n?)*)", text, re.M)
        by = [dict(re.findall(r"(\w+): *(.+)", part)) for part in re.split(r"^  - ", block[1], flags=re.M)[1:]] if block else []
        out.append({"id": f.stem, "module": f.stem.split("-")[0], "name": names.get(f.stem, ""), "status": re.search(r"^status: *(\S+)", text, re.M)[1], "by": by})
    return out


def day(d: str) -> str:
    return "/".join(reversed(d.split("-")))


def lines(finding: dict, post: list[dict]) -> list[tuple[str, str, str, str]]:
    """Destination, state, what is missing and who it depends on: one of each for every place that should hear about the finding."""
    out = []
    mine = [m for m in post if finding["id"] in m["claims"] + m.get("part", [])]
    for to in dict.fromkeys(m["to"] for m in mine):
        here = [m for m in mine if m["to"] == to]
        gone, waiting = [m for m in here if m["state"] in GONE], [m for m in here if m["state"] not in GONE]
        by = [b for b in finding["by"] if b.get("who") == to]
        state, missing, depends = [], [], []
        if gone:
            whole = [m for m in gone if finding["id"] in m["claims"]]  # `part`: the message speaks of a piece of the finding, and the page does not say "told"
            state.append(f"{'enviado' if whole else 'só uma parte, enviada'} em {day(min(m['sent'] for m in whole or gone))}")
        if by and "rows" in by[0]:
            state.append(f"ele já corrigiu {by[0]['rows']} das {by[0]['of']} linhas do achado")
        elif by:
            state.append("explicado por ele em uma nota")
        for m in waiting:
            state.append("pronto" if m["state"] == "ready" else "o resto em conferência" if gone else "em conferência")
            missing.append(m.get("missing", "") if m["state"] != "ready" else "o seu sim")
            depends.append(m.get("depends", "") if m["state"] != "ready" else "dono")
        if gone and not waiting and not (by and "rows" in by[0] and by[0]["rows"] == by[0]["of"]):
            missing.append("a resposta" if not by else "a correção do resto" if "rows" in by[0] else "os números da tabela, que ainda são os antigos")
            depends.append(to)
        out.append((to, ", ".join(state), "; ".join(missing) or "nada", "; ".join(dict.fromkeys(depends)) or "ninguém"))
    return out


def ending(m: dict) -> list[str]:
    """What is missing at the end of a message that still waits. The ones that went out do not change, and one with no text yet has no end."""
    text = m.get("text", "")
    if m.get("state") in GONE or not text or "and not written" in text:
        return []
    out = []
    if not re.search(r" *\r?\n".join(map(re.escape, END)), text):
        out.append("it has to end with the four lines of END, in tools/outbox/outbox.py")
    if not re.search(r"\bAn AI\b", text):
        out.append("say what the AI did")
    if m["state"] == "ready" and not m.get("checked"):
        out.append("say in `checked` what the owner checked, after he says it")
    if not m["claims"] and "not in the published version" not in text:
        out.append("say that this is not in the published version of the project yet")
    return out


def problems(all_findings: list[dict], post: list[dict]) -> list[str]:
    out = []
    known = {f["id"] for f in all_findings}
    for m in post:
        if m.get("state") not in STATES:
            out.append(f"{m['file']}: the state has to be one of {', '.join(STATES)}")
        if m.get("state") in GONE and not re.fullmatch(r"\d{4}-\d\d-\d\d", m.get("sent", "")):
            out.append(f"{m['file']}: it went out, and the day is missing")
        if m.get("state") not in GONE and "sent" in m:
            out.append(f"{m['file']}: it has a day of sending, and did not go out")
        if m.get("state") == "checking" and not (m.get("missing") and m.get("depends") and m.get("waits")):
            out.append(f"{m['file']}: say what is missing, who it depends on, and why it waits, for the page")
        out += [f"{m['file']}: there is no claims/{c}.yaml" for c in m["claims"] + m.get("part", []) if c not in known]
        out += [f"{m['file']}: {w}" for w in ending(m)]
    for to in {m["to"] for m in post}:
        if len([m for m in post if m["to"] == to and m["state"] == "ready"]) > 1:
            out.append(f"{to}: two messages are ready, and only one goes out at a time")
    for f in all_findings:
        if f["status"] != "withdrawn" and not any(f["id"] in m["claims"] for m in post):
            out.append(f"claims/{f['id']}.yaml: nobody is going to hear about it")
        if not f["name"]:
            out.append(f"claims/{f['id']}.yaml: it is not in the table of README.pt-BR.md")
    return out


def page(all_findings: list[dict], post: list[dict]) -> str:
    standing = [f for f in all_findings if f["status"] != "withdrawn"]
    ready = [m for m in post if m["state"] == "ready"]
    yours = sorted({m["depends"].split(": ", 1)[1] for m in post if m["state"] == "checking" and m.get("depends", "").startswith("dono: ")})
    out = ["# Caixa de saída", "", "Feita por `python tools/outbox/outbox.py`, a partir de `claims/` e das primeiras linhas de cada mensagem em `modules/<pasta>/drafts/`. Não edite aqui.", ""]
    out += ["Nada sai sozinho. Quem envia é o dono do projeto, com a conta dele, e só depois do sim. Uma mensagem por destino de cada vez, e cada linha é relida no dia do envio.", ""]
    how_many = "Nenhuma mensagem pronta" if not ready else "1 mensagem pronta" if len(ready) == 1 else f"{len(ready)} mensagens prontas"
    out += [f"**{len(standing)} achados. {how_many} para sair.**", ""]
    out += ["## Depende do dono", "", *([f"- Dar o sim: [{m['title']}](../{m['file']})" for m in ready] + [f"- {y[0].upper()}{y[1:]}" for y in yours] or ["Nada agora."]), ""]
    out += ["## As mensagens", "", "| Destino | Mensagem | Estado | O que falta | De quem depende |", "| --- | --- | --- | --- | --- |"]
    words = {"checking": "em conferência", "ready": "pronta", "sent": "", "answered": ", e respondida", "corrected": ", e o catálogo já corrigiu uma parte"}
    for m in sorted(post, key=lambda m: (m["to"], STATES.index(m["state"]) * -1, m.get("sent", ""), m["file"])):
        gone = m["state"] in GONE
        missing, depends = ("a resposta" if m["state"] == "sent" else "a correção do resto", m["to"]) if gone else (m.get("missing", "o sim"), m.get("depends", "dono"))
        out.append(f"| {m['to']} | [{Path(m['file']).stem}](../{m['file']}) | {'enviada em ' + day(m['sent']) if gone else ''}{words[m['state']]} | {missing} | {depends} |")
    out += ["", "## Os achados", "", "| | Achado | Destino | Estado | O que falta | De quem depende |", "| --- | --- | --- | --- | --- | --- |"]
    for n, f in enumerate(standing, 1):
        for k, (to, state, missing, depends) in enumerate(lines(f, post)):
            first = f"{n} | [{f['name']}](../claims/{f['id']}.yaml)" if not k else " | "
            out.append(f"| {first} | {to} | {state} | {missing} | {depends} |")
    return "\n".join(out) + "\n"


def notice(all_findings: list[dict], post: list[dict]) -> str:
    """What the owner reads on GitHub, and answers with the numbers that may go out."""
    names = {f["id"]: f["name"] for f in all_findings}
    ready = [m for m in post if m["state"] == "ready"]
    out = ["Estas mensagens estão prontas. Responda com os números que podem sair. Sem a sua resposta, nada sai.", ""]
    for n, m in enumerate(ready, 1):
        out += [f"{n}. **{m['to']}**: [{m['title']}](https://github.com/klucilla/old-light/blob/main/{m['file']})", *(f"   - {names[c]}" for c in m["claims"])]
    return "\n".join(out) if ready else ""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--notice", action="store_true")
    a = parser.parse_args()
    known, post = findings(), messages()
    wrong = problems(known, post)
    if wrong:
        print("\n".join(wrong))
        return 1
    if a.notice:
        print(notice(known, post) or "Nothing is ready.")
        return 0
    new = page(known, post)
    if a.check:
        old = PAGE.read_text("utf8") if PAGE.exists() else ""
        print("The outbox is up to date" if old == new else "docs/outbox.md is old: run python tools/outbox/outbox.py")
        return int(old != new)
    PAGE.write_text(new, "utf8", newline="\n")
    print(f"{len(known)} findings, {len(post)} messages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
