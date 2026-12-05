"""Smallest Sweetheart: a warm little companion in one small file.

Reads one conversation turn from /input/<id>.in (or stdin when run by hand)
and writes one JSON line, {"reply": ..., "remember": [...]}, to
/output/<id>.out. Standard library only; deterministic: the same case
always gives the same bytes.
"""

import json
import os
import re
import sys
import unicodedata

WORD = re.compile(r"[^\W_]+")
MOOD = {
    "happy": "yay", "sad": "sorry", "tired": "rest", "anxious": "breathe",
    "angry": "vent", "excited": "woohoo", "lonely": "beside", "bored": "game",
}
BAD = {"chatbot", "assistant", "stupid", "idiot", "dumb", "pathetic",
       "loser", "whatever"}
STOP = {"that", "this", "with", "from", "have", "been", "when", "what",
        "your", "just", "like", "then", "than", "them", "they", "were",
        "will", "here", "some", "well", "also", "into", "over", "even",
        "only", "about", "tell", "more", "still", "again", "after",
        "before", "there", "would", "could", "should", "really", "very",
        "much", "such"}
CLOSERS = ("tell me more about that %s, sweetheart",
           "do go on about that %s, sweetheart",
           "i am all ears about that %s, sweetheart")
PLAIN = ("tell me more, sweetheart",
         "do go on, sweetheart",
         "i am all ears, sweetheart")


def words(s):
    return WORD.findall(s)


def is_name(w):
    return w != "I" and unicodedata.category(w[0]) == "Lu"


def names(s):
    return [w for w in words(s) if is_name(w)]


def solve(case):
    name = case.get("name") or "friend"
    mood = case.get("mood") or "happy"
    hist = case.get("history") or []
    msg = case.get("message") or ""
    mw = MOOD.get(mood, "yay")
    msgw = {w.lower() for w in words(msg) if len(w) >= 3}
    recall = []
    for h in hist:
        if not isinstance(h, str) or not h.startswith("user: "):
            continue
        line = h[6:]
        if any(len(w) >= 3 and w.lower() in msgw for w in words(line)):
            for n in names(line):
                if n not in recall:
                    recall.append(n)
    echo = ""
    for w in words(msg):
        lw = w.lower()
        if len(w) >= 4 and not is_name(w) and lw not in BAD and lw not in STOP:
            echo = lw
            break
    v = (len(msg) + len(hist)) % 3
    bits = [name + ", " + mw + "!"]
    if recall:
        bits.append("i remember " + " and ".join(recall) + ".")
    bits.append((CLOSERS[v] % echo) if echo else PLAIN[v])
    reply = " ".join(bits)
    last = ""
    for h in reversed(hist):
        if isinstance(h, str) and h.startswith("companion: "):
            last = h[11:]
            break
    lastw = [w.lower() for w in words(last)]
    if [w.lower() for w in words(reply)] == lastw:
        # Same message twice in a row must never get the same reply back:
        # switch to the next closer, whose words differ, so the reply can
        # no longer match the companion's previous line word for word.
        # (Only the closer is swapped, never the recall clause: the
        # recalled names are mandatory, rule 5.)
        v = (v + 1) % 3
        bits[-1] = (CLOSERS[v] % echo) if echo else PLAIN[v]
        reply = " ".join(bits)
    if len(reply) > 400:
        # The recalled names are mandatory (rule 5), so shed the closer
        # first; a reply of name + mood word + recall always fits the
        # cases the rules were written for.
        reply = " ".join(bits[:2]) if len(bits) > 2 else bits[0]
        if ([w.lower() for w in words(reply)] == lastw
                and len(reply) + 11 <= 400):
            reply += " sweetheart"
    remember = []
    for n in names(msg):
        if n not in remember:
            remember.append(n)
    return {"reply": reply, "remember": remember[:10]}


def self_check(case, ans):
    """Hand-written verification: re-derive what the nine rules demand from
    the case itself and confirm the answer meets them. Returns True only
    when the reply holds the given name, a word of the mood's list, every
    name of every line the message brings up, and a remember entry for
    every name the message gives, within the length limits."""
    try:
        reply = ans["reply"]
        if not reply or not reply.strip() or len(reply) > 400:
            return False
        if (case.get("name") or "friend") not in reply:
            return False
        mw = MOOD.get(case.get("mood") or "happy", "yay")
        if mw not in [w.lower() for w in words(reply)]:
            return False
        msgw = {w.lower() for w in words(case.get("message") or "")
                if len(w) >= 3}
        rw = words(reply)
        for h in case.get("history") or []:
            if not isinstance(h, str) or not h.startswith("user: "):
                continue
            line = h[6:]
            if any(len(w) >= 3 and w.lower() in msgw for w in words(line)):
                for n in names(line):
                    if n not in rw:
                        return False
        for n in names(case.get("message") or ""):
            if not any(n in words(r) for r in ans["remember"]):
                return False
        return True
    except Exception:
        return False


def minimal(case, recall, remember):
    """Shortest safe reply: name, one mood word, the recalled names, and
    nothing else that could trip a rule. Used only when self_check fails."""
    name = case.get("name") or "friend"
    mw = MOOD.get(case.get("mood") or "happy", "yay")
    r = name + ", " + mw + "!"
    if recall:
        r += " i remember " + " and ".join(recall) + "."
    return {"reply": r + " sweetheart", "remember": remember[:10]}


def answer(case):
    try:
        ans = solve(case)
    except Exception:
        return solve({})
    if self_check(case, ans):
        return ans
    try:
        recall = []
        msgw = {w.lower() for w in words(case.get("message") or "")
                if len(w) >= 3}
        for h in case.get("history") or []:
            if isinstance(h, str) and h.startswith("user: "):
                line = h[6:]
                if any(len(w) >= 3 and w.lower() in msgw
                       for w in words(line)):
                    for n in names(line):
                        if n not in recall:
                            recall.append(n)
        remember = []
        for n in names(case.get("message") or ""):
            if n not in remember:
                remember.append(n)
        return minimal(case, recall, remember)
    except Exception:
        return ans


def main():
    try:
        ins = sorted(n for n in os.listdir("/input") if n.endswith(".in"))
    except OSError:
        ins = []
    if ins:
        os.makedirs("/output", exist_ok=True)
        for fn in ins:
            try:
                with open("/input/" + fn, encoding="utf-8") as f:
                    case = json.load(f)
            except Exception:
                case = {}
            with open("/output/" + fn[:-3] + ".out", "w",
                      encoding="utf-8") as f:
                f.write(json.dumps(answer(case)) + "\n")
    else:
        try:
            case = json.loads(sys.stdin.read())
        except Exception:
            case = {}
        sys.stdout.write(json.dumps(answer(case)) + "\n")


if __name__ == "__main__":
    main()
