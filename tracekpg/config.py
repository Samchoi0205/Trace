DATA_DIR = "data/raw"
DB_FILENAME = "data/trace.db"
USER_AGENT = "Trace/1.0/samuel.ca825@gmail.com"
REQUEST_DELAY_SECONDS = 0.5
FETCH_LOG_FILE = "data/fetch_errors.log"
SCHEMA_FILE = "schema.sql"
WIKI_ARTICLE_BASE_URL = "https://en.wikipedia.org/wiki/"
SEARCH_RESULT_LIMIT = 20
BENCHMARK_MENTION_COUNTS = [10000, 100000]
BENCHMARK_MENTIONS_PER_DOCUMENT = 50
BENCHMARK_REPEATS = 500

# --- Day 5: LLM extraction ---
# the one model used for extraction (and later checks). Change it here, nowhere else.
MODEL_NAME = "claude-opus-5-5"
# how much the model thinks before answering. Pulling names out of text is simple, so low.
EXTRACTION_EFFORT = "low"
# long articles (Palantir is ~80k characters) produce long entity lists.
EXTRACTION_MAX_TOKENS = 32000
CACHE_DIR = "data/cache"
# bump this whenever the prompt changes, so answers to the old prompt aren't mixed with new ones.
PROMPT_VERSION = "v1"
ENTITY_TYPES = ["person", "org", "place"]
EXTRACT_LOG_FILE = "data/extract_errors.log"

# --- Day 7: labeled mention pairs ---
LABEL_PAIRS_FILE = "data/labels/pairs.csv"
# fixed seed so re-running the sampler picks the same pairs.
PAIR_SAMPLE_SEED = 7
# how many pairs come from each group (stratum).
PAIRS_SHARED_WORD = 90   # same type and share a meaningful word: look-alikes
PAIRS_SAME_DOCUMENT = 30 # same type, same article: aliases with no word in common (AV / AeroVironment)
PAIRS_RANDOM = 30        # same type, anywhere: easy "different" pairs
# characters of article text shown on each side of a mention, so the labeler can tell which "Stephens" it is.
LABEL_CONTEXT_CHARS = 60
# the answer key evaluate.py scores against, and which column holds the 1 / 0 / ? labels (DEC-007).
GOLD_LABELS_FILE = "data/labels/pairs_model_labels.csv"
GOLD_LABEL_COLUMN = "model_label"
# words too common to count as "sharing a word" (lowercase).
PAIR_STOPWORDS = {
    "the", "of", "and", "for", "a", "an", "in", "on", "at", "to", "de",
    "inc", "co", "corp", "corporation", "company", "llc", "ltd", "plc", "group",
    "us", "u", "s", "united", "states", "national", "international",
}
