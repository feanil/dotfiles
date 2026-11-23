#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""render.py - turn a release-notes draft and its gaps into one HTML page.

    uv run render.py --rst draft.rst --gaps gaps.md --json notes.json -o notes.html

The page has the RST split by top-level section (``****`` underlines), each
in its own block with a copy button, a "Copy all RST" button, and the gaps
rendered below. --json is the collector's output and fills in the window
and counts; it is optional. The HTML is self-contained, written for the
Artifact tool's skeleton (no <html>/<head>/<body>), and also opens fine as
a local file.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re

SECTION_RULE = re.compile(r"^\*{3,}\s*$")


def split_sections(rst: str) -> list[tuple[str, str]]:
    lines = rst.rstrip("\n").split("\n")
    starts = [i - 1 for i in range(1, len(lines)) if SECTION_RULE.match(lines[i]) and lines[i - 1].strip()]
    if not starts:
        return [("Draft", rst.strip("\n"))]
    out = []
    for n, s in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        out.append((lines[s].strip(), "\n".join(lines[s:end]).strip("\n")))
    return out


def count_entries(body: str) -> int:
    return sum(1 for l in body.split("\n") if l.startswith("* "))


def inline_md(text: str) -> str:
    t = html.escape(text, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
               lambda m: f'<a href="{html.escape(m.group(2))}" target="_blank" rel="noopener">{m.group(1)}</a>', t)
    return t


def md_to_html(md: str) -> str:
    out, para, in_list = [], [], False

    def flush():
        nonlocal para
        if para:
            out.append(f"<p>{inline_md(' '.join(para))}</p>")
            para = []

    for line in md.split("\n"):
        if line.startswith("## "):
            flush()
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h3>{inline_md(line[3:])}</h3>")
        elif line.startswith("- "):
            flush()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline_md(line[2:])}</li>")
        elif not line.strip():
            flush()
            if in_list:
                out.append("</ul>")
                in_list = False
        elif in_list and line.startswith("  "):
            out[-1] = out[-1][:-5] + " " + inline_md(line.strip()) + "</li>"
        else:
            para.append(line.strip())
    flush()
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


CSS = """
/* Layout: one reading column; each RST section is a labelled block with its own copy button */
:root {
  --ink: #18222b;
  --muted: #5b6873;
  --line: #d7dee3;
  --paper: #f7f9fa;
  --well: #ebf0f2;
  --accent: #0f6e6a;
  --accent-ink: #ffffff;
  --warn: #9a5b00;
  --font-display: "Bricolage Grotesque", "Segoe UI", system-ui, sans-serif;
  --font-body: "Atkinson Hyperlegible", "Segoe UI", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, "SFMono-Regular", Menlo, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --ink: #e3e9ed; --muted: #97a4ae; --line: #2c3740; --paper: #12181d;
    --well: #1b232a; --accent: #4fc2b9; --accent-ink: #0b1714; --warn: #f0b45a;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --ink: #e3e9ed; --muted: #97a4ae; --line: #2c3740; --paper: #12181d;
  --well: #1b232a; --accent: #4fc2b9; --accent-ink: #0b1714; --warn: #f0b45a;
}
body {
  background: var(--paper); color: var(--ink); font-family: var(--font-body);
  font-size: 16px; line-height: 1.55;
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px));
}
.wrap { max-width: 920px; margin: 0 auto; padding-block: 40px 80px; display: grid; gap: 40px; }
header { display: grid; gap: 12px; }
.eyebrow { font-family: var(--font-mono); font-size: 12px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
h1 { font-family: var(--font-display); font-weight: 700; font-size: clamp(30px, 5vw, 44px); line-height: 1.1; margin: 0; text-wrap: balance; }
h2 { font-family: var(--font-display); font-weight: 600; font-size: 22px; margin: 0; text-wrap: balance; }
h3 { font-family: var(--font-display); font-weight: 600; font-size: 17px; margin: 28px 0 8px; }
.lede { max-width: 65ch; color: var(--muted); margin: 0; }
.facts { display: flex; flex-wrap: wrap; gap: 8px 24px; font-family: var(--font-mono); font-size: 13px; font-variant-numeric: tabular-nums; }
.facts b { color: var(--ink); font-weight: 600; }
.facts span { color: var(--muted); }
.toolbar { display: flex; flex-wrap: wrap; gap: 12px; align-items: center; }
button {
  font: 600 14px var(--font-body); cursor: pointer; border-radius: 6px;
  padding: 8px 14px; border: 1px solid var(--accent); background: transparent; color: var(--accent);
}
button.primary { background: var(--accent); color: var(--accent-ink); }
button:hover { filter: brightness(1.08); }
button:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
nav { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 14px; }
nav a { color: var(--accent); text-decoration: none; }
nav a:hover { text-decoration: underline; }
section.rst { display: grid; gap: 10px; scroll-margin-top: 16px; }
.sec-head { display: flex; flex-wrap: wrap; gap: 12px; align-items: baseline; justify-content: space-between; border-bottom: 1px solid var(--line); padding-bottom: 6px; }
.sec-head .count { font-family: var(--font-mono); font-size: 12px; color: var(--muted); font-variant-numeric: tabular-nums; }
.sec-head .right { display: flex; gap: 12px; align-items: baseline; }
pre {
  margin: 0; background: var(--well); color: var(--ink); border-radius: 6px;
  padding: 16px; overflow: auto; max-height: 32rem;
  font: 13px/1.6 var(--font-mono); white-space: pre; tab-size: 2;
}
.gaps { display: grid; gap: 4px; border-top: 3px solid var(--warn); padding-top: 16px; }
.gaps p, .gaps li { max-width: 72ch; }
.gaps ul { padding-left: 20px; margin: 4px 0; display: grid; gap: 6px; }
.gaps a { color: var(--accent); }
code { font-family: var(--font-mono); font-size: .88em; background: var(--well); padding: 1px 4px; border-radius: 3px; }
#toast {
  position: fixed; left: 50%; transform: translateX(-50%);
  bottom: calc(20px + env(safe-area-inset-bottom, 0px));
  background: var(--ink); color: var(--paper); padding: 8px 16px; border-radius: 6px;
  font-size: 14px; opacity: 0; transition: opacity .15s; pointer-events: none;
}
#toast.show { opacity: 1; }
@media (prefers-reduced-motion: reduce) { #toast { transition: none; } }
"""

JS = r"""
const toast = document.getElementById('toast');
function say(msg) { toast.textContent = msg; toast.classList.add('show'); clearTimeout(say.t); say.t = setTimeout(() => toast.classList.remove('show'), 1600); }
async function copy(text, label) {
  try { await navigator.clipboard.writeText(text); }
  catch (e) {
    const ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', '');
    ta.style.position = 'fixed'; ta.style.opacity = '0'; document.body.appendChild(ta); ta.select();
    const ok = document.execCommand('copy'); ta.remove();
    if (!ok) { say('Copy blocked: select the text and copy it by hand'); return; }
  }
  say('Copied ' + label);
}
document.querySelectorAll('[data-copy]').forEach(b => b.addEventListener('click', () => {
  const id = b.dataset.copy;
  if (id === 'all') {
    const text = [...document.querySelectorAll('pre[data-rst]')].map(p => p.textContent).join('\n\n');
    copy(text + '\n', 'all sections');
  } else {
    copy(document.getElementById(id).textContent + '\n', b.dataset.label);
  }
}));
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rst", required=True)
    ap.add_argument("--gaps")
    ap.add_argument("--json", help="collector output, for the window and counts")
    ap.add_argument("--release", help="release name, if not in --json")
    ap.add_argument("-o", "--out", required=True)
    a = ap.parse_args()

    rst = open(a.rst).read()
    sections = split_sections(rst)
    gaps = open(a.gaps).read() if a.gaps else ""
    meta = json.load(open(a.json)) if a.json else {}
    release = (a.release or meta.get("release") or "next").capitalize()
    w = meta.get("window", {})

    facts = []
    if w:
        facts.append(f"<span>window</span> <b>{w['since'][:10]} → {w['until'][:10]}</b>")
        facts.append(f"<span>cut</span> <b>{html.escape(w['branch'])} @ {w['sha'][:10]}</b>")
    if meta.get("prs"):
        flagged = sum(1 for p in meta["prs"] if p["signals"])
        facts.append(f"<span>PRs merged</span> <b>{len(meta['prs'])}</b>")
        facts.append(f"<span>flagged</span> <b>{flagged}</b>")
    if meta.get("tickets") is not None and meta.get("tickets"):
        facts.append(f"<span>DEPR tickets</span> <b>{len(meta['tickets'])}</b>")
    facts.append(f"<span>entries drafted</span> <b>{sum(count_entries(b) for _, b in sections)}</b>")

    nav = " ".join(f'<a href="#s{i}">{html.escape(t)}</a>' for i, (t, _) in enumerate(sections))
    if gaps:
        nav += ' <a href="#gaps">Gaps</a>'
    blocks = []
    for i, (title, body) in enumerate(sections):
        n = count_entries(body)
        blocks.append(f"""
<section class="rst" id="s{i}">
  <div class="sec-head"><h2>{html.escape(title)}</h2>
    <div class="right"><span class="count">{n} {'entry' if n == 1 else 'entries'}</span>
    <button type="button" id="copy-s{i}" data-copy="rst{i}" data-label="{html.escape(title)}">Copy section</button></div></div>
  <pre id="rst{i}" data-rst>{html.escape(body)}</pre>
</section>""")

    gaps_html = f'<section class="gaps" id="gaps"><h2>Gaps</h2><p class="lede">What the pipeline lost or could not settle. Feedback for the DEPR process and the person writing the notes, not text for the notes.</p>{md_to_html(gaps)}</section>' if gaps else ""
    stamp = dt.date.today().isoformat()

    page = f"""<title>{release} Release Notes Draft</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,700&family=JetBrains+Mono:wght@400;600&display=swap">
<style>{CSS}</style>
<div class="wrap">
<header>
  <div class="eyebrow">dev_op_release_notes.rst · draft {stamp}</div>
  <h1>{release} developer &amp; operator notes</h1>
  <p class="lede">Entries for changes merged since the last release cut, in the docs.openedx.org RST style. Copy a section, or all of it, into <code>source/community/release_notes/{release.lower()}/dev_op_release_notes.rst</code> and edit from there.</p>
  <div class="facts">{' '.join(f'<div>{f}</div>' for f in facts)}</div>
  <div class="toolbar"><button type="button" id="copy-all" class="primary" data-copy="all">Copy all RST</button></div>
  <nav>{nav}</nav>
</header>
{''.join(blocks)}
{gaps_html}
</div>
<div id="toast" role="status" aria-live="polite"></div>
<script>{JS}</script>
"""
    with open(a.out, "w") as f:
        f.write(page)
    print(a.out)


if __name__ == "__main__":
    main()
