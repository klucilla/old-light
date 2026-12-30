"""The queue of the daily search: the places that the collector had no room for, or got no answer about, until each one is looked at or has a reason written.

    uv run --locked python -X utf8 -m witness.search --day 2026-12-31 --state <folder> --out <empty folder> --beside <tables of witness.daily, only read>
    ... --again 2026-10-28-sn2026abc     measures one lead from zero, of this search or of the collector. It is the same as in witness.daily

The rule is in hunts/daily-night.md, in the part about the queue. The measurement and the cut are the ones of witness/daily.py.
The contract is docs/daily-search.md. Ends with 0 (it asked about some place, and search.json is in --out), 3 (nothing in the queue for today, and nobody was asked) or 1 (it did
not work, and the last line says why). The memory is written after every place. The same day again gives the same search.json, and asks for nothing.
"""
import argparse
import datetime as dt
import http.client
import json
import os
import sys
import threading
from pathlib import Path

from . import daily, hunt

FIRST = dt.date(2026, 10, 24)  # the oldest night that the collector could have taken on its first day
A_DAY, FIVE = 80, daily.MOST_LEADS  # places, and leads
IN_A_ROW, DOWN = 3, 3  # places of one night without an answer, and nights like that in one day
MANY, WEEK = 10, 7  # days without an answer, and the days between two questions after that
LAST_START, STOP = 105 * 60, 115 * 60  # seconds: no new place, and the end. The robot stops everything at 120 minutes, and then the day is lost
PATIENCE = {"timeout": 90, "turns": 3}
WAITING = "waiting"
SILENCE = (hunt.NoAnswer, OSError, ValueError, http.client.HTTPException)  # a site that is down, or a file that came broken

GONE = "on two different days, the lists did not give it as a supernova that ZTF photographed on that night and noticed only later"
LEFT = {"no usable photo": daily.LEFT["no usable photo"], "too late": f"noticed more than {daily.LATE} days after that night", "gone": GONE}


def due(x: dict, day: str) -> bool:
    """Is it to be asked today? After many days without an answer, once a week."""
    if x["answer"] != WAITING or day in (*x["silent"][-1:], x["gone"]):
        return False
    return len(x["silent"]) < MANY or (dt.date.fromisoformat(day) - dt.date.fromisoformat(x["silent"][-1])).days >= WEEK


def turn(x: dict) -> tuple:
    """The order of the rule. A whole night, which has no name yet, comes before its places."""
    return len(x["silent"]), x["entered"], x["night"], x.get("days", -1), x.get("name", "")


class Queue:
    """The memory, and one day of it."""

    def __init__(self, state: Path, out: Path, beside: Path, day: str):
        self.state, self.out, self.day, self.lock = state, out, day, threading.Lock()
        self.places, self.nights, self.leads = (daily.read(state / f) for f in ("places.json", "nights.json", "leads.json"))
        self.today = json.loads((state / "today.json").read_text("utf-8")) if (state / "today.json").is_file() else {}
        self.known = {x["name"]: x["night"] for x in daily.read(beside / "leads.json") + self.leads}
        self.asked, self.quiet, self.late, self.silent_nights, self.ended = 0, 0, 0, 0, ""
        if self.today.get("day") != day:
            self.enter(beside)

    def enter(self, beside: Path) -> None:
        if not (beside / "nights.json").is_file():
            raise ValueError("the tables of the collector are not there, so nobody knows what stayed behind")
        collected, here = daily.read(beside / "nights.json"), {(x["night"], x["name"]) for x in self.places}
        new = {"entered": self.day, "answer": WAITING, "gone": ""}
        for n in collected:
            for x in n.get("rows", []):
                if x["answer"] in ("not searched", "no answer") and (n["night"], x["name"]) not in here:
                    self.places.append({"night": n["night"], "name": x["name"], "oid": x["oid"], "days": x["days"], **new, "silent": [n["day"]] if x["answer"] == "no answer" else [], "why": x["why"]})
        seen = {n["night"] for n in collected + self.nights}
        night, out_of_reach = FIRST, dt.date.fromisoformat(self.day) - dt.timedelta(days=daily.WAIT + daily.BACK)  # the oldest that the collector can still take today
        while night < out_of_reach:
            if f"{night}" not in seen:
                self.nights.append({"night": f"{night}", **new, "silent": [], "why": "it left the window of the collector without being searched"})
            night += dt.timedelta(days=1)

    def waiting(self, night: str = "") -> list[dict]:
        return [x for x in self.nights + self.places if due(x, self.day) and x["night"].startswith(night)]

    def close(self, x: dict, answer: str, why: str = "") -> None:
        x |= {"answer": answer, "why": why, "day": self.day}

    def silence(self, x: dict, why: str) -> None:
        x["silent"] = [*x["silent"], self.day]
        n = len(x["silent"])
        x["why"] = why if n < MANY else f"no answer on {n} days, since {x['silent'][0]}, so it is asked once a week: {why}"
        self.quiet += 1

    def missing(self, x: dict, answer: str, why: str) -> None:
        """The lists answered, and it is not there. The second day closes it."""
        if x["gone"]:
            self.close(x, answer, why)
        else:
            x["gone"] = self.day

    def leave_night(self, night: str, why: str) -> None:
        for x in self.waiting(night):
            self.silence(x, why)
        self.silent_nights += 1
        print(f"night of {night}: left for another day, {why}")

    def report(self) -> dict:
        mine = [x for x in self.places if x.get("day") == self.day]
        count = {a: sum(x["answer"] == a for x in mine) for a in LEFT}
        count["too late"] += self.late
        left = [{"n": n, "why": LEFT[a]} for a, n in count.items() if n]
        left += [{"n": n, "why": why} for n, why in ((self.quiet, "a site did not answer, and they stay in the queue"),
                                                     (len(self.waiting()) if self.ended else 0, f"they stay in the queue: {self.ended}")) if n]
        return {"looked": sum(x["answer"] in daily.LOOKED for x in mine), "of": daily.OF, "rule": daily.RULE, "left_out": left,
                "leads": [daily.as_lead(x) for x in self.leads if x["found"] == self.day]}

    def save(self) -> None:
        """After every place, so that whoever stops the program finds the day as it was after the last one."""
        with self.lock:
            search = self.report()
            left = sum(x["answer"] == WAITING for x in self.nights + self.places)
            said = f"the queue: looked at {search['looked']}, {len(search['leads'])} leads, {left} still in it{'. ' if self.ended else ''}{self.ended}"
            self.today = {"day": self.day, "said": said, "search": search}
            for file, rows in (("places.json", self.places), ("nights.json", self.nights), ("leads.json", self.leads)):
                daily.remember(self.state / file, rows)
            daily.leave(self.state, "today.json", self.today)
            daily.leave(self.out, "search.json", search)

    def stop(self) -> None:
        """At the end of the time, wherever the program is. The place in the middle was not looked at."""
        self.lock.acquire()
        done = (self.out / "search.json").is_file()
        print(f"{self.today['said']}. Stopped at the end of the time" if done else "It did not work: the time ended before the first answer", flush=True)
        os._exit(0 if done else 1)


def looked_up(night: str, names: set[str] | None = None) -> tuple[list[dict], list[dict]]:
    """The photos of a night, and the supernovas noticed only after it: all of them, or only these names."""
    date = dt.date.fromisoformat(night)
    shot = daily.pieces(date)
    return shot, daily.later([s for s in daily.supernovas(date) if names is None or s["name"] in names], shot) if shot else []


def open_night(q: Queue, n: dict) -> dict[str, dict]:
    """A whole night that the collector never searched: its places enter the queue in its turn."""
    shot, found = looked_up(n["night"])
    if not shot:
        if daily.worked(dt.date.fromisoformat(n["night"])):
            raise hunt.NoAnswer("ZTF sent alerts that night, and its photos are not public yet")
        q.close(n, "shut", "no photo, and ZTF sent no alert: the dome stayed shut, or it was cloudy")
    elif not found:
        q.missing(n, "no supernova", "on two different days, no supernova was noticed after it in the places it photographed")
    else:
        near = [s for s in found if s["days"] <= daily.LATE]
        q.late += len(found) - len(near)
        q.close(n, "opened")
        n |= {"places": len(found), "too_late": len(found) - len(near)}
        q.places += [{"night": n["night"], "name": s["name"], "oid": s["oid"], "days": round(s["days"], 2), "entered": n["entered"], "silent": [], "gone": "", "answer": WAITING, "why": ""} for s in near]
    print(f"night of {n['night']}: {n['answer']}, {len(found)} supernovas noticed only later")
    return {s["name"]: s for s in found}


def look(q: Queue, x: dict, s: dict | None) -> None:
    """One place, by the rule of the collector."""
    if not s:
        return q.missing(x, "gone", GONE)
    if s["days"] > daily.LATE:
        return q.close(x, "too late", LEFT["too late"])
    q.asked += 1
    line = daily.answer(s, dt.date.fromisoformat(x["night"]))
    x |= {k: line[k] for k in ("days", "photos", "usable", "signals")}
    q.close(x, line["answer"], line["why"])
    if line["answer"] == "lead":
        if x["name"] in q.known:
            x["why"] = f"the same star was already a lead, of the night of {q.known[x['name']]}"
        else:
            q.leads.append(line | {"found": q.day})
            q.known[x["name"]] = x["night"]


def run(q: Queue, clock: daily.Clock) -> str:
    if q.today.get("day") == q.day:  # the same day again: the same answer
        daily.leave(q.out, "search.json", q.today["search"])
        return q.today["said"]
    if not q.waiting():
        asleep = sum(x["answer"] == WAITING for x in q.nights + q.places)
        raise daily.Nothing(f"no place is to be asked about today, and {asleep} wait for another day" if asleep else "the queue is empty")
    stars, silent = {}, {}
    while rows := q.waiting():
        q.ended = (f"{FIVE} leads in one day, which is strange, so somebody should look at the program" if sum(x["found"] == q.day for x in q.leads) == FIVE else
                   f"the limit of {A_DAY} places in one day" if q.asked == A_DAY else
                   "the time of one day" if clock.left() <= 0 else
                   f"{DOWN} nights did not answer, so a site is down" if q.silent_nights == DOWN else "")
        if q.ended:
            break
        x = min(rows, key=turn)
        night = x["night"]
        try:
            if "name" not in x:
                stars[night] = open_night(q, x)
            elif night not in stars:
                stars[night] = {s["name"]: s for s in looked_up(night, {y["name"] for y in rows if y["night"] == night and "name" in y})[1]}
        except SILENCE as e:
            q.leave_night(night, f"{type(e).__name__}, {e}"[:200])
        else:
            if "name" in x:
                try:
                    look(q, x, stars[night].get(x["name"]))
                    silent[night] = 0
                except SILENCE as e:
                    q.silence(x, f"{e}"[:200] or type(e).__name__)
                    silent[night] = silent.get(night, 0) + 1
                print(f"  {night} {x['name']}: {x['answer']}, {x.get('signals', [])} {x['why']}", flush=True)
                if silent.get(night) == IN_A_ROW:
                    q.leave_night(night, f"{IN_A_ROW} places in a row got no answer")
        q.save()
    q.save()
    return q.today["said"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--day")
    parser.add_argument("--state", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--beside", type=Path)
    parser.add_argument("--again", metavar="LEAD")
    a = parser.parse_args()
    if not a.again and not (a.day and a.state and a.beside):
        parser.error("--day, --state and --beside are needed, or --again")
    hunt.AGENT, hunt.ASKING.tries, daily.PATIENCE = {"User-Agent": daily.AGENT}, 4, PATIENCE
    try:
        if a.again:
            print(daily.once_more(a.again, a.out))
            return 0
        clock, q = daily.Clock(LAST_START), Queue(a.state, a.out, a.beside, a.day)
        end = threading.Timer(STOP, q.stop)
        end.daemon = True
        end.start()
        print(run(q, clock))
        end.cancel()
    except daily.Nothing as e:
        print(f"Nothing new: {e}")
        return 3
    except Exception as e:  # the robot shows the last line
        print(f"It did not work: {type(e).__name__}, {e}".replace("\n", " "))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
