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
- I write the implementation myself. Use Claude Code to review, debug and explain.
  Don't write features for me unless I explicitly ask you to.
- When I ask you to find or fix a bug: explain what's wrong and why before proposing a
  fix. Don't fix it silently.
- When I ask for a review: point out problems. Don't rewrite the file.
- Don't refactor or "improve" code beyond what I asked about.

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

## 4. Progress (as of the last commit, Oct 14, 2026)

Last commit: `5b93d7f`, "Add query functions, mentions index, and index benchmark"

**Days 1–4 done**
- `config.py`: all settings (paths, user agent, request delay, search limit, benchmark sizes)
- `fetch.py`: `fetch_article()` (idempotent, skips already-saved files, handles network
  errors and missing titles), `fetch_companies()` (category members, `ns == 0` filter),
  `log_failure()`
- `schema.sql`: the four tables with foreign keys, plus index `idx_mentions_doc` on
  `mentions(document_id)`
- `db.py` (SQLite): connection with `sqlite3.Row` and foreign keys turned on,
  `init_db`, document insert/get/count/keyword search, mention insert (single and
  batch), mentions by document, mentions joined to document titles,
  create/drop/explain index
- `load.py`: `load_documents()` loads fetched files into the database
- `benchmark_index.py`: times mention lookups with and without the index, at 10k and 100k mentions
- Tests: `tests/test_db.py`, `tests/test_fetch.py`

**Not started**
- `extract.py`: empty (Days 5–6)
- `resolve.py`: empty (Days 7–9)
- Hand-labeled evaluation set: doesn't exist yet
- FastAPI, RAG answers with citations: not started (Days 10–11)
- Docker, CI workflow, PostgreSQL: not started. The database is SQLite.
- `MODEL_NAME` in `config.py` is still a placeholder

**Next step:** Day 5, LLM extraction in `extract.py`.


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
