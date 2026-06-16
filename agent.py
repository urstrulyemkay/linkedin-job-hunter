"""LinkedIn Job Hunter + CV Tailor

Scrapes LinkedIn for roles matching your criteria via Apify, then uses Claude
to rank every job and generate a fully tailored 2-page CV markdown for each
top match — all in a single API call.

Usage:
  python agent.py --title "Senior Product Manager" --location "India" \
                  --profile ./my-profile.md --top 3

Environment variables:
  ANTHROPIC_API_KEY           — required
  APIFY_TOKEN                 — required (free tier: $5/month credit)
  APIFY_LINKEDIN_ACTOR_ID     — optional (default: curious_coder~linkedin-jobs-scraper)
  CLAUDE_MODEL                — optional (default: claude-sonnet-4-6)
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

import anthropic
import httpx

MODEL        = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")
APIFY_ACTOR  = os.getenv("APIFY_LINKEDIN_ACTOR_ID", "curious_coder~linkedin-jobs-scraper")
APIFY_BASE   = "https://api.apify.com/v2"


# ── Apify scraper ────────────────────────────────────────────────────────────

def scrape_jobs(title: str, location: str, count: int, token: str) -> list[dict]:
    params = {"keywords": title, "location": location, "f_TPR": "r2592000", "sortBy": "DD"}
    url = "https://www.linkedin.com/jobs/search/?" + urlencode(params)
    payload = {"urls": [url], "count": min(count, 50), "scrapeCompany": False}
    endpoint = f"{APIFY_BASE}/acts/{APIFY_ACTOR}/run-sync-get-dataset-items?token={token}"
    print(f"Scraping LinkedIn for '{title}' in {location}...", file=sys.stderr)
    r = httpx.post(endpoint, json=payload, timeout=180)
    r.raise_for_status()
    return r.json() if isinstance(r.json(), list) else []


def normalize(raw: dict) -> dict:
    def first(*keys):
        for k in keys:
            v = raw.get(k)
            if isinstance(v, str) and v.strip(): return v.strip()
            if isinstance(v, dict):
                n = v.get("name") or v.get("title")
                if isinstance(n, str) and n.strip(): return n.strip()
        return ""
    return {
        "title":       first("title", "jobTitle"),
        "company":     first("companyName", "company"),
        "location":    first("location", "jobLocation"),
        "link":        first("link", "jobUrl", "url"),
        "description": first("descriptionText", "description")[:2000],
        "posted":      first("postedAt", "postedTime"),
        "seniority":   first("seniorityLevel", "experienceLevel"),
    }


# ── Claude prompt ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """\
You are a senior product leader's job search assistant. You will:
1. Rank the scraped jobs by fit against the operator's profile.
2. For each top match, write a fully tailored 2-page CV in markdown.

CV rules (non-negotiable):
- 2 pages max. No filler.
- Lead with metrics: ARR, users, team size, revenue impact.
- Mirror the JD's language in the summary and bullets.
- Bullets: 105-125 characters each. Start with an action verb.
- No em-dashes, no arrows, no fabricated numbers.
- Reframe job titles to match the role if defensible.
- No objectives section. Start with Summary.

Output format:
## Job N — [Company] — [Title]
**Fit score:** N/10
**Why:** one sentence
**Gap:** one sentence (honest)

### Tailored CV
```markdown
[full CV here]
```
---
"""


def run(title: str, location: str, profile: str, top: int, scrape_count: int) -> str:
    token = os.environ.get("APIFY_TOKEN", "")
    if not token:
        sys.exit("APIFY_TOKEN not set in environment")

    jobs = [normalize(j) for j in scrape_jobs(title, location, scrape_count, token)]
    jobs = [j for j in jobs if j["title"]]
    print(f"Scraped {len(jobs)} jobs. Sending to Claude...", file=sys.stderr)

    jobs_text = "\n\n".join(
        f"### Job {i}\nTitle: {j['title']}\nCompany: {j['company']}\n"
        f"Location: {j['location']}\nPosted: {j['posted']}\nLink: {j['link']}\n"
        f"Description:\n{j['description']}"
        for i, j in enumerate(jobs[:25], 1)
    )

    user_message = (
        f"## My Profile\n{profile}\n\n"
        f"## Scraped Jobs ({len(jobs)} total, showing top 25)\n{jobs_text}\n\n"
        f"Rank these jobs by fit. Produce tailored CVs for the top {top} matches."
    )

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    response = client.messages.create(
        model=MODEL,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    result = response.content[0].text

    out_dir = Path(os.getenv("OUTPUTS_DIR", "./outputs"))
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower())[:40]
    out_path = out_dir / f"{ts}-{slug}.md"
    out_path.write_text(result)
    print(f"Saved → {out_path}", file=sys.stderr)
    return result


def main():
    parser = argparse.ArgumentParser(description="Scrape LinkedIn jobs and generate tailored CVs with Claude")
    parser.add_argument("--title",    required=True,  help="Job title to search for")
    parser.add_argument("--location", default="India", help="Location (default: India)")
    parser.add_argument("--profile",  required=True,  help="Path to your profile/CV markdown file")
    parser.add_argument("--top",      type=int, default=3, help="Number of CVs to generate (default: 3)")
    parser.add_argument("--count",    type=int, default=30, help="Jobs to scrape (default: 30)")
    args = parser.parse_args()

    profile = Path(args.profile).read_text()
    print(run(args.title, args.location, profile, args.top, args.count))


if __name__ == "__main__":
    main()
