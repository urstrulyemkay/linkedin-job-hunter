# linkedin-job-hunter

Scrape LinkedIn for roles that match your target title, then use Claude to rank every match and generate a tailored 2-page CV for each top pick — in one command.

## What it does

1. Hits LinkedIn job search via Apify (no browser, no cookies, no LinkedIn account needed)
2. Sends all scraped JDs + your profile to Claude in a single API call
3. Claude ranks by fit, writes a reason for each score, and generates a fully tailored CV that mirrors the JD's language

## Quickstart

```bash
git clone https://github.com/urstrulyemkay/linkedin-job-hunter
cd linkedin-job-hunter
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # set ANTHROPIC_API_KEY + APIFY_TOKEN
```

Write your profile in markdown (`profile.md`), then:

```bash
python agent.py \
  --title "Senior Product Manager" \
  --location "India" \
  --profile ./profile.md \
  --top 3
```

Output: a markdown file in `./outputs/` with fit scores + tailored CVs for the top 3 matches.

## Profile format

Plain markdown works. Include: summary, work history with metrics, education, skills. Example:

```markdown
## Summary
Product leader with 8 years building marketplace products at scale...

## Experience
**AVP of Product — ACME Corp (2022–present)**
- Grew GMV from ₹200Cr to ₹800Cr in 18 months by...
```

## CV rules Claude follows

- 2 pages max
- Mirrors the JD's language and keywords
- Every bullet: 105–125 chars, starts with action verb
- Leads with metrics (ARR, users, revenue impact)
- No em-dashes, no filler, no fabricated numbers

## Environment variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Anthropic key |
| `APIFY_TOKEN` | Yes | Apify key (free: $5/month credit) |
| `APIFY_LINKEDIN_ACTOR_ID` | No | Default: `curious_coder~linkedin-jobs-scraper` |
| `CLAUDE_MODEL` | No | Default: `claude-sonnet-4-6` |
| `OUTPUTS_DIR` | No | Default: `./outputs` |

## Cost

Apify free tier: ~$5/month credit, enough for 3–5 runs/day.
Claude: one API call per run, ~$0.02–0.05 per run depending on job count.

## License

MIT
