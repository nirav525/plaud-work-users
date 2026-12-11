# Plaud's work users: a growth brief from public App Store reviews

**The brief:** [report/Plaud_Work_Users_Brief.pdf](report/Plaud_Work_Users_Brief.pdf) (1 page)

I put this together for Plaud's Global Strategy team. The question: is demand for Plaud Team already visible
in how people use Plaud today, and what stands in the way?

## Findings in short

- 42% of 695 recent Plaud reviews (291) describe using it for work. Those reviewers rate it 4.7, vs 3.5 for
  everyone else.
- Teams are forming without a sales process: people buy devices for colleagues and roll Plaud out to staff.
- What work users ask for (sharing without the reader logging in, Outlook, Salesforce) already exists in Plaud
  Team. The gap is discovery, not product. The exception is remembered speaker names, removed in 4.0: the most
  common complaint in 1-star reviews since October 2026.
- Three moves: offer Team at the moment of need (sharing, calendar, several users on one work domain), bring
  back remembered speakers, and prove it with an 8-week sales-team pilot. If 2% of work users bring a team of
  four, that is roughly $14M in new ARR (range: $7M at 1% to $36M at 5%).

## How it was done

| Step | File | What it does |
|---|---|---|
| 1 | `collect_reviews.py` | Pulls the most recent reviews (up to 500 per app per country) for Plaud, Otter, Granola, Fireflies, Read AI and Notta from Apple's public review feed (US, UK, CA, AU). 2,639 reviews on 2026-12-10. |
| 2 | `data/tags/plaud_*.txt` | One line per Plaud review: job type, work use (1/0), and what the reviewer asks for. Schema at the top of the first file. |
| 3 | `analyze.py` | Joins tags to reviews and recomputes every figure in the brief (`results.json`) and the charts (`report/charts/`). |
| 4 | `report/brief.html` | The brief, printed to PDF. |

`data/plaud_tagged.csv` holds review IDs, dates, ratings and tags, without the review text. Run
`collect_reviews.py` to fetch the text again (newer reviews will have arrived since).

```bash
python3 collect_reviews.py   # optional: refetch reviews into data/raw/
python3 analyze.py           # rebuild results.json and charts
```

## Limits

- Reviewers are not a random sample of users, and unhappy reviewers often don't say how they use Plaud.
- Tags are one reader's judgement. I used Claude to speed up the reading and checked the results myself; they
  were not double-coded.
- App Store only (Reddit blocks scripted access). IT and compliance buyers don't write App Store reviews, so
  security and procurement blockers aren't sized here.
- Market inputs: 3M+ users (Plaud's site), ~50% paid (CEO via Bloomberg, Jun 2026), Team at UK list £20/user/month (~$300/yr); work share and team size come from the reviews. Product features checked against Plaud's Team page on 2026-12-10.

Independent analysis from public data. Not affiliated with Plaud.
