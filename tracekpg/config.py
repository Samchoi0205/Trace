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
