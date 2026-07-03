# AI Career Path Recommender

A personalized career recommendation tool for students and interns. Users input their
skills and interests, and the system suggests matching career paths, tools to learn,
and a step-by-step learning roadmap — then tracks their skill progress over time.

Built to satisfy the brief: *"Design an AI system to suggest career paths based on
intern profiles. Input skills and interests. AI suggests learning paths and job roles.
Track progress over time."*

## How it works (architecture)

The system is deliberately two-layered, which is worth understanding (and worth
explaining in an interview or write-up):

1. **Matching layer (real ML, always on, explainable)**
   Skills and interests for both the user and each of 12 career profiles are
   vectorized with **TF-IDF** and compared using **cosine similarity**
   (`recommender.py`). This is deterministic, needs no API key, and gives an
   auditable match score — you can explain exactly *why* a recommendation was made.

2. **Generation layer (optional, OpenAI API)**
   For the top match, the OpenAI API turns the raw match into a natural-language,
   personalized roadmap referencing the user's specific skills. If no API key is
   configured, the app automatically falls back to a clear template built from the
   same underlying data — so the app is fully functional without any paid API usage.

3. **Persistence layer (SQLite)**
   User profiles, generated recommendations, and skill-progress logs are stored in
   a local SQLite database (`database.py`), enabling the "track progress over time"
   requirement via a real dashboard, not just a one-off output.

4. **Interface (Streamlit)**
   `app.py` ties it together into three tabs: profile input + recommendations,
   a progress tracker with a proficiency-over-time line chart, and a history view.

```
career_recommender/
├── app.py                  # Streamlit UI (entry point)
├── recommender.py          # TF-IDF matching + OpenAI roadmap generation
├── database.py              # SQLite persistence (users, profiles, progress)
├── data/
│   └── careers.json        # 12 career profiles: skills, tools, learning paths
├── demo/
│   └── trailhead_demo.html # Standalone interactive demo (no install needed)
├── requirements.txt
├── .env.example
└── README.md
```

## Standalone demo (no install needed)

`demo/trailhead_demo.html` is a self-contained, client-side preview of the app —
just open it in any browser. It reimplements the same TF-IDF matching logic in
JavaScript against the same 12 career profiles, plus a progress tracker and
session history. Useful for sharing with someone who doesn't want to set up
Python, or for a quick visual walkthrough before running the real app.

It's styled as a "trail map" — career paths as routes, learning steps as
waypoints, skill growth as an elevation profile — since it doubles as a small
design exercise alongside the functional build. Note that its data resets on
refresh; only the full Streamlit app persists progress in SQLite.

## Setup

**1. Install dependencies** (Python 3.10+ recommended):
```bash
pip install -r requirements.txt
```

**2. (Optional) Enable AI-generated roadmaps**
Copy `.env.example` to `.env` and add your OpenAI API key:
```bash
cp .env.example .env
# then edit .env and paste your key
```
The app works fully without this step — it just uses template roadmaps instead of
AI-generated ones.

**3. Run the app**
```bash
streamlit run app.py
```
This opens the app in your browser at `http://localhost:8501`.

## Using the app

1. Enter your name in the sidebar (creates or loads your profile).
2. Go to **Get Recommendations**: pick your skills, describe your interests, click
   "Get My Recommendations." You'll see your top 3 career matches with match scores
   and a personalized roadmap for the best match.
3. Go to **Progress Tracker**: log skills and proficiency (1-5) as you learn them.
   Over multiple sessions this builds a line chart showing your growth — genuinely
   useful to revisit each month of a semester.
4. Go to **History** to see all past recommendations generated for you.

## Extending it further (good next steps for your portfolio)

- Swap TF-IDF for sentence embeddings (e.g. `sentence-transformers`) for smarter
  matching on free-text interests.
- Add a "skill gap" view: for the top match, highlight exactly which required
  skills are missing, sorted by importance.
- Deploy publicly on Streamlit Community Cloud and link it from your CV/GitHub.
- Add more career profiles to `data/careers.json` — it's plain JSON, easy to extend.

## Notes for submission

This project intentionally combines a classical ML technique (TF-IDF + cosine
similarity, taught in most intro AI/ML courses) with a modern LLM API layer, plus a
real database for state — so it demonstrates more than a single API call wrapped in
a UI, which is the difference between a toy demo and a "pro level" project.
