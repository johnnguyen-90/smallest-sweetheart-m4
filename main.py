import json
import os
import re

W = re.compile(r"[^\W_]+")
MOOD = {"happy": "yay", "sad": "sorry", "tired": "rest",
        "anxious": "breathe", "angry": "vent", "excited": "woohoo",
        "lonely": "company", "bored": "game"}


def words(s):
    return W.findall(s)


def names(s):
    return [w for w in words(s) if w != "I" and w[0].isupper()]


def answer(case):
    msg = case["message"]
    big = {w.lower() for w in words(msg) if len(w) > 2}
    recall = []
    prev = None
    for h in case["history"]:
        if h.startswith("user: "):
            line = h[6:]
            if any(len(w) > 2 and w.lower() in big for w in words(line)):
                for n in names(line):
                    if n not in recall:
                        recall.append(n)
        elif h.startswith("companion: "):
            prev = h[11:]
    reply = case["name"] + ", " + MOOD[case["mood"]] + "!"
    if recall:
        reply += " " + " and ".join(recall) + "."
    if prev is not None and [w.lower() for w in words(reply)] == \
            [w.lower() for w in words(prev)]:
        reply = "oh " + reply
    rem = []
    for n in names(msg):
        if n not in rem:
            rem.append(n)
    return {"reply": reply, "remember": rem[:10]}


def main():
    try:
        files = os.listdir("/input")
    except OSError:
        files = []
    for f in sorted(files):
        if f.endswith(".in"):
            with open("/input/" + f, encoding="utf-8") as fh:
                case = json.load(fh)
            os.makedirs("/output", exist_ok=True)
            with open("/output/" + f[:-3] + ".out", "w",
                      encoding="utf-8") as fh:
                fh.write(json.dumps(answer(case)) + "\n")


main()
