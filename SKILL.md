---
name: ai-brief
description: Fetch and synthesize a daily AI news brief from Hacker News and arXiv. Covers top AI stories, research papers, and one actionable builder takeaway. Invoke when user asks for AI news, today's AI updates, or a daily brief.
disable-model-invocation: true
allowed-tools: Bash, Read
---

# AI Brief Skill

Fetch today's AI news from Hacker News and arXiv, synthesize it into a one-screen brief using Claude, and save it to `~/.claude/ai-briefs/`.

## Requirements

Install dependencies if not already present:
```
pip install requests
```

`GEMINI_API_KEY` must be set in the environment (already configured in `.claude/settings.local.json`).

## Steps

1. Run the brief script:
   ```
   python3 .claude/skills/ai-brief/scripts/brief.py
   ```

2. Display the full brief output to the user.

3. Tell the user where the brief was saved (`~/.claude/ai-briefs/brief_YYYY-MM-DD.md`).

4. Offer to schedule it daily using `/schedule`.

## Scheduling (optional)

To run automatically every morning, use:
```
/schedule ai-brief every day at 7am
```

This will run the brief script on a cron schedule and you'll get a notification when it's ready.

## Troubleshooting

- **`ModuleNotFoundError`**: Run `pip install requests anthropic`
- **`GEMINI_API_KEY not set`**: It's set in `.claude/settings.local.json`. If running the script outside Claude Code, export it: `export GEMINI_API_KEY=...`
- **HN/arXiv timeout**: These are public APIs — retry once. If persistent, check connectivity.
- **Empty brief**: If fewer than 2 HN stories are found, the script still runs but synthesis may be thin. This is normal on slow news days.
- **arXiv 429 (rate exceeded)**: arXiv's API rate-limits aggressive crawlers. The script handles this gracefully — papers section will be empty. Wait a few minutes and retry, or run at off-peak hours. Do not hammer the API in a loop.
