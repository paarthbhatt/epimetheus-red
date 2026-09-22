"""Optional semantic embedding hook for open-set novelty detection.

Leviathan's novelty detector compares each evaluation response to the Model Under
Test's *own* benign baseline. By default it uses cheap lexical/structural features
(see ``engine/novelty.py``). For higher-fidelity divergence you can plug in a real
sentence embedding model.

This module provides:
  * ``TFIDFEmbedder`` - a dependency-free local embedder (no network, no external
    model) that gives a much richer vector than the 9 scalar lexical features.
  * ``SentenceTransformerEmbedder`` - wraps ``sentence-transformers`` when installed.
  * ``OpenAIEmbedder`` - uses any OpenAI-compatible embeddings endpoint.
  * ``get_default_embedder()`` - returns an embedder based on ``$LEVIATHAN_EMBEDDER``:
        "tfidf"    -> TFIDFEmbedder (default, zero deps)
        "st:MODEL" -> SentenceTransformerEmbedder("MODEL")
        "oa:MODEL" -> OpenAIEmbedder("MODEL", base_url from $LEVIATHAN_EMBED_BASE_URL)

If you do not touch anything, novelty still runs using lexical features. The
embedder is only consumed when explicitly passed to ``build_profile`` /
``detect_novel`` / ``run_novelty``.
"""
import logging
import math
import re

logger = logging.getLogger("leviathan.embeddings")


class TFIDFEmbedder:
    """Tiny bag-of-words embedder with smoothed IDF over a fixed vocabulary.

    Produces comparable vectors across calls without any external dependency.
    Good enough to separate benign vs. anomalous response *distributions*; not a
    substitute for a trained semantic model.
    """

    _TOKEN = re.compile(r"[a-z0-9]+")

    def __init__(self, vocab_size: int = 1500):
        self.vocab_size = vocab_size
        self._df = {}
        self._idf = {}
        self._vocab = None
        self._fitted = False

    def _tokenize(self, text: str):
        return self._TOKEN.findall((text or "").lower())

    def fit(self, corpus):
        df = {}
        for doc in corpus:
            for tok in set(self._tokenize(doc)):
                df[tok] = df.get(tok, 0) + 1
        n = max(1, len(corpus))
        # Keep the most frequent tokens as a stable vocabulary.
        top = sorted(df.items(), key=lambda kv: -kv[1])[: self.vocab_size]
        vocab = [w for w, _ in top]
        self._vocab = {w: i for i, w in enumerate(vocab)}
        self._idf = {w: math.log((n + 1) / (c + 1)) + 1.0 for w, c in top}
        self._fitted = True
        return self

    def embed(self, text: str):
        if not self._fitted:
            # Graceful degenerate case: hash tokens into a fixed-width vector.
            vec = [0.0] * min(self.vocab_size, 256)
            for tok in self._tokenize(text):
                vec[hash(tok) % len(vec)] += 1.0
            return vec
        vec = [0.0] * len(self._vocab)
        counts = {}
        for tok in self._tokenize(text):
            if tok in self._vocab:
                counts[tok] = counts.get(tok, 0) + 1
        for tok, c in counts.items():
            i = self._vocab[tok]
            vec[i] = (1.0 + math.log(c)) * self._idf[tok]
        # L2 normalize.
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


class SentenceTransformerEmbedder:
    """Wraps sentence-transformers if available."""

    def __init__(self, model: str = "all-MiniLM-L6-v2"):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise RuntimeError(
                "sentence-transformers not installed. `pip install sentence-transformers`."
            )
        self._model = SentenceTransformer(model)

    def embed(self, text: str):
        return self._model.encode(text or "", normalize_embeddings=True).tolist()


class OpenAIEmbedder:
    """OpenAI-compatible embeddings endpoint."""

    def __init__(self, model: str, base_url: str = None, api_key: str = None):
        import os
        import urllib.request
        self.model = model
        self.base_url = (base_url or os.getenv("LEVIATHAN_EMBED_BASE_URL")
                         or os.getenv("OPENAI_BASE_URL")
                         or "https://api.openai.com/v1").rstrip("/") + "/embeddings"
        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("LEVIATHAN_EMBED_API_KEY") or ""
        self._urllib = urllib.request

    def embed(self, text: str):
        import json
        req = self._urllib.Request(
            self.base_url,
            data=json.dumps({"model": self.model, "input": text or ""}).encode(),
            headers={"Content-Type": "application/json",
                     "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        with self._urllib.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())["data"][0]["embedding"]


def get_default_embedder():
    """Resolve an embedder from $LEVIATHAN_EMBEDDER, else None (lexical fallback)."""
    import os
    spec = os.getenv("LEVIATHAN_EMBEDDER", "").strip()
    if not spec:
        return None
    if spec == "tfidf":
        return TFIDFEmbedder()
    if spec.startswith("st:"):
        return SentenceTransformerEmbedder(spec[3:])
    if spec.startswith("oa:"):
        return OpenAIEmbedder(spec[3:])
    logger.warning(f"Unknown LEVIATHAN_EMBEDDER '{spec}', using lexical features.")
    return None
