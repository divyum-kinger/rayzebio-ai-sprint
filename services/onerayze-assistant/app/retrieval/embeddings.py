"""Turns text into vectors (lists of numbers) so we can compare meaning, not just words.

Example: cosine(embed(["gloves"])[0], embed(["hand protection"])[0]) is high (close to 1),
even though the two texts share no word. BM25 cannot see that, embeddings can.
Uses the local model "all-MiniLM-L6-v2" (no network call per question).
"""

# Small, fast sentence model (about 90 MB, 384 numbers per text). Chosen because it runs
# on a laptop CPU and embeds all ~485 sections in a few seconds. We did not compare others.
MODEL_NAME = "all-MiniLM-L6-v2"

# The model is big, so we load it only the first time it is needed (not at import time).
# This also lets the tests import this file without sentence-transformers installed.
# load_model() fills this variable; until then it is None.
MODEL = None

# Section text -> its vector. Each section is embedded once per process, because the
# sections never change while the service runs and embedding is the slow part.
VECTOR_CACHE = {}


def load_model():
    """Return the model, loading it on the first call only."""
    global MODEL
    if MODEL is None:
        # Imported here on purpose, see the comment on MODEL.
        from sentence_transformers import SentenceTransformer
        MODEL = SentenceTransformer(MODEL_NAME)
    return MODEL


def embed(texts: list[str]) -> list[list[float]]:
    """One vector per text. Vectors are normalised (length 1), so cosine = dot product."""
    model = load_model()
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    result = []
    for vector in vectors:
        result.append(vector.tolist())
    return result


def embed_cached(texts: list[str]) -> list[list[float]]:
    """Like embed(), but a text that was embedded before is not embedded again."""
    missing = []
    for text in texts:
        if text not in VECTOR_CACHE and text not in missing:
            missing.append(text)
    if len(missing) > 0:
        new_vectors = embed(missing)
        for index in range(len(missing)):
            VECTOR_CACHE[missing[index]] = new_vectors[index]

    result = []
    for text in texts:
        result.append(VECTOR_CACHE[text])
    return result


def cosine(a: list[float], b: list[float]) -> float:
    """Similarity of two vectors: 1 = same direction, 0 = unrelated.

    Both vectors are already normalised, so the dot product is the cosine.
    """
    total = 0.0
    for index in range(len(a)):
        total = total + a[index] * b[index]
    return total
