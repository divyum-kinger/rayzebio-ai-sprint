"""BM25 scoring written out by hand (no extra packages needed).

Example: bm25_scores(tokenize("glove pairs"), [tokenize(t) for t in texts])
returns one number per text, higher means a better match.
"""
import math

# K1 and B are the textbook defaults (1.5 and 0.75). We did not tune them,
# so the baseline stays easy to explain.
K1 = 1.5  # how fast repeating a word stops adding score
B = 0.75  # how strongly long sections are penalised


def tokenize(text: str) -> list[str]:
    """Lowercase and split on anything that is not a letter or digit.

    No stemming and no stop-word list: simplest thing first, add only if recall is short.
    """
    tokens = []
    word = ""
    for character in text.lower():
        if character.isalnum():
            word = word + character
        else:
            if word != "":
                tokens.append(word)
            word = ""
    if word != "":
        tokens.append(word)
    return tokens


def count_documents_with_word(docs_tokens: list[list[str]]) -> dict:
    """For each word, in how many sections does it appear at least once?"""
    counts = {}
    for tokens in docs_tokens:
        for word in set(tokens):
            counts[word] = counts.get(word, 0) + 1
    return counts


def bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]], k1: float = K1, b: float = B) -> list[float]:
    """Return one BM25 score per section.

    In plain words: words that are rare across all sections count more,
    and long sections are penalised a bit, so a short section that
    mentions the word is preferred over a long one.

    score = sum over query words of
        idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * length / average_length))
    idf = ln(1 + (N - n + 0.5) / (n + 0.5))   N = sections, n = sections with the word
    """
    total = len(docs_tokens)
    if total == 0:
        return []
    average_length = sum(len(tokens) for tokens in docs_tokens) / total
    docs_with_word = count_documents_with_word(docs_tokens)

    scores = []
    for tokens in docs_tokens:
        scores.append(score_one(query_tokens, tokens, docs_with_word, total, average_length, k1, b))
    return scores


def score_one(query_tokens, tokens, docs_with_word, total, average_length, k1, b) -> float:
    """BM25 score of a single section for the query."""
    length = len(tokens)
    score = 0.0
    for word in set(query_tokens):
        tf = tokens.count(word)
        if tf == 0:
            continue
        n = docs_with_word[word]
        idf = math.log(1 + (total - n + 0.5) / (n + 0.5))
        length_part = 1 - b + b * length / average_length
        score = score + idf * (tf * (k1 + 1)) / (tf + k1 * length_part)
    return score
