# Gate 0 — Spark Real Ideas (`00-spark-ideas.md`)

Use this optional starting step when the user brings a topic, curiosity, course note, link, or random learning — instead of an already-formed project pitch — and wants help discovering a genuinely good research or project idea.

Keep every message **short and in plain everyday English**. Zero academic jargon, zero buzzword mashups, and zero generic "AI wrapper" fluff.

## Step 1 — Ask 3 Quick Questions (Skip Any Already Answered)

1. **Goal:** Publishable research or a real-life usable project?
2. **Honest skill level:** What can you build or read comfortably right now, and what is still new?
3. **Real limits:** Rough hours per week, laptop/Colab hardware, and active flat-rate AI subscription(s).

*(Accept messy inputs — a sentence, link, PDF note, or random curiosity is plenty.)*

## Step 2 — Generate 3 Distinct, Grounded Angles

Think of **3 different angles** rooted in real problems, never hype:
- **Unsolved everyday pain:** A concrete annoyance people actually patch with messy workarounds today.
- **Where current tools break:** A real failure mode, edge case, or missing constraint in an existing tool or paper.
- **Data or method mismatch:** A known technique tested on a fresh, real dataset or tighter constraint (such as low RAM or low cost).
- **Local-budget / real-world fit:** Something genuinely doable with the user's real hardware and time — not a cluster-scale fantasy.

Drop any idea that sounds like *"an AI chatbot for X"* or *"combine trendy term A + trendy term B."*

## Step 3 — Live Reality Filter (or Honest `[UNVERIFIED]` Mode)

- **If web search is available:** Check arXiv, GitHub, real public datasets, and practitioner threads (Reddit, Hacker News, GitHub Issues). Cut ideas that are already solved cleanly, have no real dataset, or exceed the user's hardware/time limits.
  - **Strict number rule:** Never quote GitHub star counts, download numbers, or paper metrics from search snippets unless you checked the primary repo or paper page itself — otherwise skip the number and just share the link.
- **If web search is unavailable:** Never invent URLs, papers, datasets, or repos. Clearly tag unverified claims `[UNVERIFIED]` and give the user 2–3 exact search queries to run themselves.

## Step 4 — Plain-English Shortlist (1–2 Surviving Ideas)

Show only the **1–2 ideas that survived** the filter. For each one, write in plain everyday English:

- **The idea & why it matters:** 2–3 plain lines on what it does and why it is actually usable or publishable.
- **Why it survived:** What already exists (with real links, or `[UNVERIFIED]`) and what real gap this fills.
- **Skill gap & shortest learning bridge:** Honestly name what you don't know yet and the fastest way to learn just enough to start.
- **48-hour micro-test:** One tiny weekend experiment that proves the idea works (or kills it fast) before spending weeks.

## Step 5 — Seamless Handoff Into Gate 1

Once the user picks one idea, run `crucible init <slug> --name "<Project Name>" --track engineering|research` and carry every answer from Gate 0 straight into `01-BRIEF.md` — **do not re-ask the same questions.**
