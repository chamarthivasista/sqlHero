#!/usr/bin/env python3
"""Fills the practice-question section at the bottom of every topics/*.md file.

Each topic file has a marker:  <!-- PRACTICE:START topics=a,b -->  ...  <!-- PRACTICE:END -->
Questions whose `topic` matches are pulled from questions.py. Re-run after editing questions.py.
"""
import re
from pathlib import Path

from questions import Q
from qa import QA
from glossary import G, terms_for

PAT = re.compile(r"(<!-- PRACTICE:START topics=([^>]*?) -->)(.*?)(<!-- PRACTICE:END -->)", re.S)


def render(topics):
    qs = [x for x in Q if x["topic"] in topics]
    qs.sort(key=lambda x: (x["level"], x["id"]))
    if not qs:
        return "\n_No runnable SQL exercises here; see the conceptual questions below._\n\n"
    out = ["\n"]
    for x in qs:
        tag = f" · {x['company']}" if x.get("company") else ""
        out.append(f"### {x['id']} · {x['title']}  _(Level {x['level']}{tag})_\n{x['prompt']}\n\n"
                   f"Answer in `answers/{x['id']}.sql` → `python3 practice.py check {x['id']}`\n\n")
    return "".join(out)


for f in sorted(Path(__file__).parent.glob("topics/*.md")):
    text = f.read_text()
    new = PAT.sub(lambda m: f"{m.group(1)}{render([t.strip() for t in m.group(2).split(',')])}{m.group(4)}", text)
    keys = [t.strip() for m in PAT.finditer(new) for t in m.group(2).split(",")]
    topic_qs = [x for x in Q if x["topic"] in keys]
    blob_cs = "\n".join(x["prompt"] + " " + x["title"] for x in topic_qs) + "\n".join(f"{a} {b}" for _, a, b in QA.get(f.name[:2], []))
    blob_ci = "\n".join(x["solution"] for x in topic_qs)
    seen = {}
    for t, full, exp in terms_for(blob_cs + "\n" + G.get(f.name[:2], ""), blob_ci):
        seen.setdefault(t, (full, exp))
    gl = ""
    if f.name[:2] in G or seen:
        gl = "<!-- GLOSSARY:START -->\n## Terminology for Hard & Expert questions\n" + G.get(f.name[:2], "") + "\n"
        if seen:
            gl += "\n### Abbreviations & keywords used in this topic\n| Term | Stands for | Meaning |\n|---|---|---|\n" + "".join(
                f"| `{t}` | {'SQL keyword/function' if full == 'SQL' else full} | {exp} |\n" for t, (full, exp) in seen.items())
        gl += "<!-- GLOSSARY:END -->\n\n"
    new = re.sub(r"<!-- GLOSSARY:START -->.*?<!-- GLOSSARY:END -->\n\n?", "", new, flags=re.S)
    if gl:
        new = new.replace("\n---\n## Practice Questions", "\n" + gl + "---\n## Practice Questions", 1)
    qa = QA.get(f.name[:2])
    if qa:
        block = "<!-- QA:START -->\n## Interview Q&A\n" + "".join(
            f"\n**[{lv}] {qq}**  \n{aa}\n" for lv, qq, aa in qa) + "<!-- QA:END -->\n"
        new = re.sub(r"\n?<!-- QA:START -->.*?<!-- QA:END -->\n?", "\n", new, flags=re.S).rstrip() + "\n\n" + block
    f.write_text(new)
    print("updated", f.name)
