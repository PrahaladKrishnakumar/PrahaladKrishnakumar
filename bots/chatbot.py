"""Codon, the chatbot on my profile page.

A visitor opens an issue with a title that starts with "Codon:". GitHub runs
this script, which compares the words of the title with a fixed list of
answers, writes one comment and closes the issue. The visitor's text is only
compared with that list. It is never run and never repeated.
"""
import json
import os
import re
import urllib.request
from pathlib import Path

ANSWERS = json.loads((Path(__file__).parent / "answers.json").read_text())
MENU = "I know about these subjects: the **thesis**, the breast cancer **benchmark**, current work (**now**), **papers**, **code**, **tools**, the **name** in DNA, **contact** and the **spider**. Open a new issue with a title such as `Codon: thesis`."
SIGN = "\n\n---\n*Codon, a bot with fixed answers.*"


def answer(title):
    words = set(re.findall(r"[a-z0-9-]+", title.lower().partition(":")[2]))
    score = {topic: len(words & set(entry["words"])) for topic, entry in ANSWERS.items()}
    best = max(score, key=score.get)
    if not score[best]:
        return "I do not have an answer for that. " + MENU + SIGN
    return ANSWERS[best]["answer"] + SIGN


def send(method, url, data):
    request = urllib.request.Request(url, json.dumps(data).encode(), method=method, headers={
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"})
    urllib.request.urlopen(request, timeout=20).close()


if __name__ == "__main__":
    issue = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["issue"]
    send("POST", issue["url"] + "/comments", {"body": answer(issue["title"])})
    send("PATCH", issue["url"], {"state": "closed"})
