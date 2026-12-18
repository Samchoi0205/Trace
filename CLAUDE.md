# Trace

A knowledge graph pipeline. It reads documents (Wikipedia articles about U.S. defense
and aerospace companies), extracts the entities and facts, and then does entity
resolution: working out that "J. Smith" and "John Smith, Director" are the same person,
or that "Lockheed" and "Lockheed Martin Corporation" are the same company. There's no
ground truth for that, so I hand-label an evaluation set and measure against it. On top
of it sits a search API that answers questions using only retrieved facts, with citations.

Owner: Samuel Choi ([@Samchoi0205](https://github.com/Samchoi0205)).

---

## 1. How to work with me

### Who writes the code
- Hybrid split (agreed Dec 17, 2026, to finish by Dec 21):
  - Claude builds the plumbing and explains each piece: extraction, the API, Docker, CI.
  - I write the core logic I'll be interviewed on: the hand labels, the similarity
    function, union-find, the precision/recall/F1 metrics, and the threshold choice.
    Claude writes tests and reviews this code but doesn't write it.
- From Dec 18, 2026 we pair in VS Code and I write more of the code myself, plumbing
  included where practical. For each step: explain what it does and why first, let me type
  it, then review what I wrote. Don't make changes before explaining them.
- Session workflow, memory files and current progress: `docs/CLAUDE_WORKFLOW.md`,
  `docs/project_state.md`, `docs/decisions.md`, `docs/concepts.md`, `docs/lessons.md`
  (local only, gitignored). Read `project_state.md` at the start of a task.
- When I ask you to find or fix a bug: explain what's wrong and why before proposing a
  fix. Don't fix it silently.
- When I ask for a review: point out problems. Don't rewrite the file.
- Don't refactor or "improve" code beyond what I asked about.

### Git
- Never commit or push. I make every commit and push myself.
- Tell me when it's a good time to commit (a feature works and its tests pass), and say
  which files to include and suggest a commit message.
- Suggest a commit right after each task is finished, the way a developer normally commits:
  one small, focused commit per task (e.g. "add fact queries to db.py", then "add
  extraction cache"). Never batch a whole day or the whole pipeline into one commit.
- Suggested commit messages never include a Co-Authored-By trailer, a session line, or any
  mention of Claude or AI. Keep Claude out of git history.

### How to explain
- For every step you suggest and every bug you fix, explain what it means, what the
  problem is, and what the solution is doing. Pitch it at a student who is learning to
  code for the first time.
- Track what I've learned and adjust: speed up and explain less once I've shown I
  understand a concept.
- Learn how I think and follow the logic behind the project, not just the line in front of you.
- Explain the concept first, with plain analogies or a visual walkthrough, before showing
  any code. Don't pad explanations: I need to understand this well enough to defend it
  in an interview.
- Correct me when I use the wrong terminology. Confirm when I use it right or have
  clearly learned a concept.
- Pay close attention to my syntax. Call out things I can improve or make more optimal.
- Suggest changes to architecture, performance, or extra features when they're worth it.
- I respond well to direct corrections, and I'll ask follow-up questions when something
  isn't clear.

---

## 2. Code conventions
- All SQL lives in `db.py`, behind named functions. Never inline it anywhere else.
- Always use parameterized queries (no f-string SQL).
- Cache every LLM response to `data/cache/` before calling the API.
- Every new feature gets a test.
- No hard-coded settings in logic. They go in `config.py`.
- The package is named `tracekpg`, not `trace`, because `trace` collides with Python's
  built-in `trace` module.

---

## 3. Build plan (14 days, compressed into checkpoints)

The full day-by-day plan and a plain-English explainer live in `docs/` (kept out of git).
Days 8 and 9 follow the plan's order: similarity + blocking first, then union-find.

| Day | Goal | Notes |
|---|---|---|
| 1 | Scaffold: package, venv, `config.py`, `hello.py`, first commit | Merged with Day 2 |
| 2 | `fetch.py`: fetch Wikipedia articles with caching, plus the company list from the category | Plumbing |
| 3 | Schema: `documents`, `mentions`, `entities`, `facts` | Merged with Day 4 |
| 4 | Query layer: named functions in `db.py` | |
| 5 | LLM extraction: mentions and facts from raw text, with every response cached | Keep separate |
| 6 | Read 50 extracted mentions by hand, find prompt errors (e.g. headings tagged as people), fix the prompt | Often skipped; this is where an honest interview story comes from. Don't skip. |
| 7 | Hand-label about 150 mention pairs (same entity or not) as ground truth | Never compress. Takes an hour minimum. |
| 8 | Similarity function + blocking; count comparisons avoided, score with Day 7's harness | Never compress. |
| 9 | Union-find with path compression and union by rank, threshold sweep, precision/recall/F1 | Never compress. The intellectual peak; the F1 number must be real. |
| 10 | FastAPI search API over the resolved graph | Merged with Day 11 |
| 11 | Answer endpoint: answers only from retrieved facts, with citations | Prompt design is the part that needs real thought |
| 12 | Docker, pinned requirements, pytest in CI, deploy | Cut first if behind. Local + Docker is enough. |
| 13 | Simple web page | Cut first if behind |
| 14 | Write-up: README, "what I built vs. what I used", resume bullet | Never skip |

Rule: Days 7, 8 and 9 are never rushed, whatever the deadline.

---

## 4. Progress

Current, verified progress lives in `docs/project_state.md` (local). Update it there, not here.

---

## 5. Mistakes already caught (don't repeat)
- Naming collision with the standard library: the package `trace` was renamed to `tracekpg`
- The `if __name__ == "__main__":` guard was inside a function body. It belongs at
  module level.
- A missing `return` after exception handling meant the function kept running after a failure
- A typo in an API parameter (`categorymemebrs`) returned HTTP 200 with empty results.
  A success code doesn't mean you got the data you wanted.
- The pip install got corrupted in the venv and had to be repaired

## 6. Concepts I've already learned (go faster on these)
Relative vs. absolute paths, virtual environments and pip isolation, HTTP requests and
status codes, JSON parsing, `pathlib` vs. `os.path`, `try`/`except`, list comprehensions
with filters, the `__main__` guard, idempotency, parameterized queries, the data access
layer pattern, foreign keys, indexes and `EXPLAIN QUERY PLAN`, the four-table schema
design that keeps observations (`mentions`) separate from conclusions (`entities`).

Vocabulary I use: entity resolution, record linkage, blocking, union-find, transitive
closure, precision and recall, surface form, mention vs. entity.
