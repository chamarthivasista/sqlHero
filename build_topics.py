#!/usr/bin/env python3
"""Fills the practice-question section at the bottom of every topics/*.md file.

Each topic file has a marker:  <!-- PRACTICE:START topics=a,b -->  ...  <!-- PRACTICE:END -->
Questions whose `topic` matches are pulled from questions.py. Re-run after editing questions.py.
"""
import re
from pathlib import Path

from questions import Q

PAT = re.compile(r"(<!-- PRACTICE:START topics=([^>]*?) -->)(.*?)(<!-- PRACTICE:END -->)", re.S)


def render(topics):
    qs = [x for x in Q if x["topic"] in topics]
    qs.sort(key=lambda x: (x["level"], x["id"]))
    if not qs:
        return "\n_No runnable SQL exercises here; see the conceptual questions below._\n\n"
    out = ["\n"]
    for x in qs:
        out.append(f"### {x['id']} · {x['title']}  _(Level {x['level']})_\n{x['prompt']}\n\n"
                   f"Answer in `answers/{x['id']}.sql` → `python3 practice.py check {x['id']}`\n\n")
    return "".join(out)


for f in sorted(Path(__file__).parent.glob("topics/*.md")):
    text = f.read_text()
    new = PAT.sub(lambda m: f"{m.group(1)}{render([t.strip() for t in m.group(2).split(',')])}{m.group(4)}", text)
    f.write_text(new)
    print("updated", f.name)
