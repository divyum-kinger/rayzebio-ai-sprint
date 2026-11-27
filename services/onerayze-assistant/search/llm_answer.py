"""Asks an LLM (through OpenRouter) to answer from the given sections only.

Example: answer_with_llm("How many vacation days?", citations) returns a contract AskResult:
{"status": "ANSWERED", "answer": "25 days [1]", "citations": [...], "conflict": False, "mode": "LLM"}.
Any doubt (LLM says NOT_FOUND, no [n] reference, error, timeout) gives the NOT_FOUND result.
Only sections the caller may read are ever passed in, so hidden text never leaves the service.
"""
import json
import os
import urllib.request

# The contract requires exactly this text for NOT_FOUND.
NOT_FOUND_ANSWER = "Not found in documents you can access."

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Give up after this many seconds. The brief wants /ask under 5 s at p95, and a slow LLM
# should become "not found" rather than a hanging request. 20 s is a generous upper limit.
TIMEOUT_SECONDS = 20

# Upper limit on the reply length. The model "thinks" before it answers and the thinking
# uses these tokens too: a test call with max_tokens=5 came back with an empty answer.
# 1000 leaves room for the thinking plus a short answer, and still caps the cost.
MAX_TOKENS = 1000


def not_found_result() -> dict:
    """The fixed result when nothing matches or the answer cannot be trusted."""
    return {
        "status": "NOT_FOUND",
        "answer": NOT_FOUND_ANSWER,
        "citations": [],
        "conflict": False,
        "mode": "BASELINE",
    }


def build_prompt(question: str, citations: list[dict]) -> str:
    """Numbered sections [1]..[n] followed by the rules and the question."""
    lines = ["You answer questions about company documents.", ""]
    for index in range(len(citations)):
        citation = citations[index]
        # The status matters in history mode: QA can get an EFFECTIVE and a DRAFT version of
        # the same section, and a question like "what does the draft say?" needs to tell them apart.
        lines.append("[%d] %s (%s), status %s" % (
            index + 1, citation["display"], citation["section_title"], citation["status"]))
        lines.append(citation["text"])
        lines.append("")
    lines.append("Rules:")
    lines.append("- Answer only from the sections above.")
    lines.append("- Cite each fact as [n], where n is the section number.")
    lines.append("- If the sections do not contain the answer, reply exactly NOT_FOUND.")
    lines.append("- Never give a number that is not written in a section.")
    lines.append("- Keep the answer short.")
    lines.append("")
    lines.append("Question: " + question)
    return "\n".join(lines)


def call_openrouter(prompt: str) -> str:
    """Send the prompt to OpenRouter and return the reply text.

    Raises an error on any problem; answer_with_llm turns that into NOT_FOUND.
    Never print or log the key or the question here.
    """
    key = os.environ["OPENROUTER_API_KEY"]
    body = {
        "model": os.environ["OPENROUTER_MODEL"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,  # same input should give (nearly) the same answer
        "max_tokens": MAX_TOKENS,
    }
    request = urllib.request.Request(
        OPENROUTER_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key,
            # Some hosts reject urllib's default agent name, so we send our own.
            "User-Agent": "onerayze-assistant",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        data = json.loads(response.read().decode("utf-8"))
    # Only "content" is the answer. It can be None when the model ran out of tokens
    # while thinking, so callers must handle None (parse_reply does).
    return data["choices"][0]["message"]["content"]


def is_not_found_reply(reply: str) -> bool:
    """True when the LLM said NOT_FOUND (maybe with quotes or a full stop around it)."""
    cleaned = reply.strip().strip("`'\" ").upper()
    return cleaned.startswith("NOT_FOUND")


def find_references(reply: str) -> list[int]:
    """Numbers written like [2] in the reply, in order of appearance (repeats included)."""
    numbers = []
    position = 0
    while True:
        start = reply.find("[", position)
        if start == -1:
            break
        end = reply.find("]", start)
        if end == -1:
            break
        inside = reply[start + 1:end].strip()
        if inside.isdigit():
            numbers.append(int(inside))
        position = start + 1
    return numbers


def cited_sections(reply: str, citations: list[dict]) -> list[dict]:
    """Only the sections the reply refers to, in order of first mention, no duplicates.

    A number outside 1..n is ignored (the LLM made it up).
    """
    chosen = []
    for number in find_references(reply):
        if number < 1 or number > len(citations):
            continue
        citation = citations[number - 1]
        if citation not in chosen:
            chosen.append(citation)
    return chosen


def parse_reply(reply: str, citations: list[dict]) -> dict:
    """Turn the LLM reply into an AskResult. When unsure, say NOT_FOUND (the safe answer)."""
    if reply is None or reply.strip() == "":
        # No answer text at all (for example the model ran out of tokens).
        return not_found_result()
    if is_not_found_reply(reply):
        return not_found_result()
    chosen = cited_sections(reply, citations)
    if len(chosen) == 0:
        # An answer that points at no section cannot be checked, so we do not trust it.
        return not_found_result()
    return {
        "status": "ANSWERED",
        "answer": reply.strip(),
        "citations": chosen,
        "conflict": False,
        "mode": "LLM",
    }


def answer_with_llm(question: str, citations: list[dict], call_llm=None) -> dict:
    """Answer from the citations with the LLM, or return the NOT_FOUND result.

    call_llm is a function that takes the prompt and returns the reply text.
    The default is the real OpenRouter call; tests pass a fake function so they need no network.
    """
    if len(citations) == 0:
        return not_found_result()  # nothing to read, so no LLM call (and no cost)
    if call_llm is None:
        call_llm = call_openrouter
    try:
        reply = call_llm(build_prompt(question, citations))
    except Exception:
        # Timeout, bad key, bad JSON, network error: all become "not found".
        # We do not print the error because it could contain the request.
        return not_found_result()
    return parse_reply(reply, citations)


def check_connection() -> tuple:
    """Setup check: send a 1-word prompt. Returns (True or False, model id). Prints nothing."""
    model = os.environ.get("OPENROUTER_MODEL", "")
    try:
        reply = call_openrouter("Reply with one word: OK")
    except Exception:
        return False, model
    return reply is not None and reply.strip() != "", model
