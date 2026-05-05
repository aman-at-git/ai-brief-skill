#!/usr/bin/env python3
"""Fetch AI news from HN + arXiv, synthesize with Claude, save + print brief."""

import os
import sys
import datetime
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    import requests
except ImportError:
    print("Missing dependency: pip install requests", file=sys.stderr)
    sys.exit(1)

KEYWORDS = {"ai", "llm", "model", "agent", "gpt", "claude", "gemini", "mistral",
            "openai", "anthropic", "diffusion", "transformer", "neural", "inference",
            "benchmark", "fine-tun", "rag", "embedding", "multimodal"}

ATOM = {"atom": "http://www.w3.org/2005/Atom"}

ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_MODEL = "claude-haiku-4-5-20251001"


def fetch_hn_stories(limit=30, max_results=6):
    try:
        ids = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json", timeout=15
        ).json()[:limit]
    except Exception as e:
        print(f"HN fetch error: {e}", file=sys.stderr)
        return []

    stories = []
    for sid in ids:
        try:
            s = requests.get(
                f"https://hacker-news.firebaseio.com/v0/item/{sid}.json", timeout=10
            ).json()
            title = s.get("title", "").lower()
            if any(k in title for k in KEYWORDS):
                stories.append({
                    "title": s["title"],
                    "url": s.get("url", f"https://news.ycombinator.com/item?id={sid}"),
                    "score": s.get("score", 0),
                    "comments": s.get("descendants", 0),
                })
        except Exception:
            continue
    stories.sort(key=lambda x: x["score"], reverse=True)
    return stories[:max_results]


def fetch_arxiv_papers(max_results=5):
    url = (
        "http://export.arxiv.org/api/query"
        "?search_query=cat:cs.AI+OR+cat:cs.LG"
        "&sortBy=submittedDate&sortOrder=descending"
        f"&max_results={max_results}"
    )
    try:
        resp = requests.get(url, timeout=30, allow_redirects=True)
        if resp.status_code != 200:
            print(f"arXiv returned {resp.status_code}: {resp.text[:80]}", file=sys.stderr)
            return []
        root = ET.fromstring(resp.text)
    except Exception as e:
        print(f"arXiv fetch error: {e}", file=sys.stderr)
        return []

    papers = []
    for entry in root.findall("atom:entry", ATOM):
        title_el = entry.find("atom:title", ATOM)
        id_el = entry.find("atom:id", ATOM)
        summary_el = entry.find("atom:summary", ATOM)
        if title_el is None or id_el is None:
            continue
        papers.append({
            "title": title_el.text.strip().replace("\n", " "),
            "url": id_el.text.strip(),
            "summary": (summary_el.text or "").strip()[:400] if summary_el is not None else "",
        })
    return papers


def build_prompt(stories, papers):
    hn_block = "\n".join(
        f"- [{s['title']}]({s['url']}) (score: {s['score']}, comments: {s['comments']})"
        for s in stories
    ) or "No HN stories found."

    arxiv_block = "\n".join(
        f"- [{p['title']}]({p['url']})\n  Summary: {p['summary']}"
        for p in papers
    ) or "No arXiv papers found."

    return f"""You are a senior intelligence analyst writing daily briefs for indie AI builders and developers.

Compress the following raw stories into a one-screen brief with EXACTLY this structure:

# AI Brief — {datetime.date.today().strftime('%B %d, %Y')}

## TL;DR
- [bullet 1, max 15 words]
- [bullet 2, max 15 words]
- [bullet 3, max 15 words]

## Top Stories
[3-4 items, each with a bold title, one sentence summary, and a "**Why it matters:**" one-liner]

## Research Drop
[2 papers, each with title, one sentence on what it does, and a "**Builder takeaway:**" line]

## Action for Indies
[1 concrete action a developer can take today based on today's news]

## Full Sources
[numbered list of all URLs used]

---

Rules:
- No emojis except section headers if needed
- No hedging language ("it seems", "might be", "could")
- If uncertain about something, omit it
- Keep total output under 600 words
- Use plain Markdown only

## Raw Input

### Hacker News AI Stories
{hn_block}

### arXiv Papers (cs.AI / cs.LG)
{arxiv_block}
"""


def synthesize(prompt):
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY not set", file=sys.stderr)
        sys.exit(1)

    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": ANTHROPIC_MODEL,
        "max_tokens": 4096,
        "temperature": 0.3,
        "messages": [{"role": "user", "content": prompt}],
    }

    resp = requests.post(ANTHROPIC_API_URL, headers=headers, json=payload, timeout=60)
    if resp.status_code != 200:
        print(f"Claude API error {resp.status_code}: {resp.text[:300]}", file=sys.stderr)
        sys.exit(1)

    data = resp.json()
    return data["content"][0]["text"]


def save_brief(brief_text):
    today = datetime.date.today().strftime("%Y-%m-%d")
    out_dir = Path.home() / ".claude" / "ai-briefs"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"brief_{today}.md"
    out_path.write_text(brief_text, encoding="utf-8")
    return out_path


def main():
    print("Fetching HN stories...", file=sys.stderr)
    stories = fetch_hn_stories()

    print("Fetching arXiv papers...", file=sys.stderr)
    papers = fetch_arxiv_papers()

    print(f"Found {len(stories)} HN stories, {len(papers)} papers. Synthesizing...", file=sys.stderr)
    prompt = build_prompt(stories, papers)
    brief = synthesize(prompt)

    out_path = save_brief(brief)
    print(f"Saved to {out_path}", file=sys.stderr)
    print(brief)


if __name__ == "__main__":
    main()
