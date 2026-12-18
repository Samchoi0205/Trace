import argparse
import json
from datetime import datetime
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from tracekpg import db
from tracekpg.config import (
    CACHE_DIR,
    DB_FILENAME,
    ENTITY_TYPES,
    EXTRACT_LOG_FILE,
    EXTRACTION_EFFORT,
    EXTRACTION_MAX_TOKENS,
    MODEL_NAME,
    PROMPT_VERSION,
)

# sends each document to the model, gets back the people / orgs / places it names plus simple facts,
# caches the raw answer to disk, then stores it as rows in mentions and facts.

# reads ANTHROPIC_API_KEY from .env into the environment, so the key never appears in code.
load_dotenv()

SYSTEM_PROMPT = """You extract entities and facts from encyclopedia articles about U.S. defense and aerospace companies.

Entities: every person, organization and place the article names.
- "person": a named individual (e.g. "Palmer Luckey", "J. Smith").
- "org": a named company, agency, military branch, university or other organization.
- "place": a named city, state, country, region or military base.
- Copy each name exactly as it is written in the article (its surface form). Do not expand,
  correct or merge names: if the article writes both "Lockheed" and "Lockheed Martin", list both.
- List each distinct surface form once.
- Skip section headings, job titles without a name, products, weapons systems, dates and numbers.

Facts: short (subject, predicate, object) statements the article states directly.
- The subject must be one of the entity names you listed, written exactly the same way.
- Use a short lowercase predicate such as "founded by", "headquartered in", "acquired", "ceo of".
- Only include facts stated in the article. Do not add outside knowledge."""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "entities": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "type": {"type": "string", "enum": ENTITY_TYPES},
                },
                "required": ["text", "type"],
                "additionalProperties": False,
            },
        },
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "subject": {"type": "string"},
                    "predicate": {"type": "string"},
                    "object": {"type": "string"},
                },
                "required": ["subject", "predicate", "object"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["entities", "facts"],
    "additionalProperties": False,
}


class ExtractionError(Exception):
    pass


def log_failure(message):
    print(message)
    Path(EXTRACT_LOG_FILE).parent.mkdir(parents=True, exist_ok=True)
    with open(EXTRACT_LOG_FILE, "a") as f:
        f.write(f"{datetime.now().isoformat()} {message}\n")


# one file per document per model per prompt version, e.g. data/cache/claude-sonnet-5-5/v1/42.json.
# a different model or prompt gives different answers, so each combination gets its own folder.
def cache_path(document_id, cache_dir=CACHE_DIR, model=MODEL_NAME, prompt_version=PROMPT_VERSION):
    return Path(cache_dir) / model / prompt_version / f"{document_id}.json"


# the one place the program talks to the model. Returns (raw text, unparsed; token usage, for cost tracking).
def call_model(client, title, text):
    # streaming avoids HTTP timeouts on long answers; get_final_message() waits for the whole reply.
    with client.beta.messages.stream(
        model=MODEL_NAME,
        max_tokens=EXTRACTION_MAX_TOKENS,
        # if a safety check declines (defense text can trip one), the API retries on another model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={
            "effort": EXTRACTION_EFFORT,
            "format": {"type": "json_schema", "schema": OUTPUT_SCHEMA},
        },
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Article title: {title}\n\n{text}"}],
    ) as stream:
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        raise ExtractionError(f"model declined ({message.stop_details})")
    if message.stop_reason == "max_tokens":
        raise ExtractionError("answer was cut off at max_tokens")

    raw_text = next(block.text for block in message.content if block.type == "text")
    usage = {"input_tokens": message.usage.input_tokens, "output_tokens": message.usage.output_tokens}
    return raw_text, usage


# returns the parsed extraction as a dict, or raises ExtractionError if it isn't the expected shape.
def parse_extraction(raw_text):
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise ExtractionError(f"not valid JSON: {e}")

    if not isinstance(data, dict) or not isinstance(data.get("entities"), list) or not isinstance(data.get("facts"), list):
        raise ExtractionError("JSON is missing the entities or facts list")
    return data


# checks the cache first, so each document costs one API call ever (per prompt version).
# the raw text is saved before parsing: if parsing fails, the bad answer is still on disk to look at.
def get_extraction(client, document, cache_dir=CACHE_DIR):
    path = cache_path(document["id"], cache_dir)

    if path.exists():
        raw_text = json.loads(path.read_text())["raw"]
    else:
        raw_text, usage = call_model(client, document["title"], document["raw_text"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"model": MODEL_NAME, "prompt_version": PROMPT_VERSION, "usage": usage, "raw": raw_text}))

    return parse_extraction(raw_text)


# where the name first appears in the text, or None if the model wrote it differently from the article.
def find_offset(raw_text, surface_text):
    position = raw_text.find(surface_text)
    return position if position != -1 else None


# replaces this document's mentions and facts with the new extraction. Returns (mentions, facts, facts_dropped).
def save_extraction(conn, document, extraction):
    db.delete_extraction_for_document(conn, document["id"])

    mention_ids = {}
    for entity in extraction["entities"]:
        surface_text = entity["text"].strip()
        if not surface_text or surface_text in mention_ids:
            continue
        offset = find_offset(document["raw_text"], surface_text)
        mention_ids[surface_text] = db.insert_mention(conn, document["id"], surface_text, entity["type"], offset)

    facts_saved = 0
    facts_dropped = 0
    for fact in extraction["facts"]:
        # a fact must hang off a mention; if the model named a subject it didn't list, there's nothing to attach it to.
        subject_id = mention_ids.get(fact["subject"].strip())
        if subject_id is None:
            facts_dropped += 1
            continue
        db.insert_fact(conn, document["id"], subject_id, fact["predicate"].strip(), fact["object"].strip())
        facts_saved += 1

    return len(mention_ids), facts_saved, facts_dropped


# returns True if the document was extracted and saved, False if it failed (and was logged).
def extract_document(conn, client, document_id, cache_dir=CACHE_DIR):
    document = db.get_document(conn, document_id)
    if document is None:
        log_failure(f"No document with id {document_id}")
        return False

    try:
        extraction = get_extraction(client, document, cache_dir)
    except (ExtractionError, anthropic.APIError) as e:
        log_failure(f"Extraction failed for {document['title']} (id {document_id}): {e}")
        return False

    mentions, facts, dropped = save_extraction(conn, document, extraction)
    conn.commit()
    note = f", {dropped} facts dropped" if dropped else ""
    print(f"  {document['title']}: {mentions} mentions, {facts} facts{note}")
    return True


def extract_all(document_ids=None, db_path=DB_FILENAME):
    conn = db.get_connection(db_path)
    client = anthropic.Anthropic()
    ids = document_ids if document_ids is not None else db.get_all_document_ids(conn)

    succeeded = 0
    for i, document_id in enumerate(ids, start=1):
        print(f"{i}/{len(ids)}")
        if extract_document(conn, client, document_id):
            succeeded += 1

    print(f"Done: {succeeded}/{len(ids)} documents, {db.count_mentions(conn)} mentions, {db.count_facts(conn)} facts in database")
    conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract entities and facts with the LLM.")
    parser.add_argument("--title", help="extract only the document with this exact title")
    parser.add_argument("--limit", type=int, help="extract only the first N documents")
    args = parser.parse_args()

    ids = None
    if args.title or args.limit:
        conn = db.get_connection()
        if args.title:
            ids = [d["id"] for d in db.search_documents_by_keyword(conn, args.title) if d["title"] == args.title]
        else:
            ids = db.get_all_document_ids(conn)[: args.limit]
        conn.close()
    extract_all(ids)
