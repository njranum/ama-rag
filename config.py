"""Shared runtime config for the RAG backend.

Loads `.env` (stdlib, no dependency) and records the **locked embedding model + dimension**
(M0.5-01) — the seam shared by Layer 1 (ingestion) and Layer 2 (query). This module is the
single source of truth for that lock; both pipelines import it so they cannot drift apart.
"""

from __future__ import annotations

import os
from pathlib import Path

_ENV_PATH = Path(__file__).resolve().parent / ".env"


def load_env(path: Path = _ENV_PATH) -> None:
    """Minimal `.env` loader: `KEY=VALUE` lines into os.environ; never overrides existing."""
    if not path.exists():
        return
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()

# --- Locked embedding model (M0.5-01) — the L1<->L2 seam --------------------------------
# Hosted on Pinecone Inference. Chunks embed as input_type="passage", queries as "query".
# TRAP: llama-text-embed-v2 defaults to 1024 dims — 384 requires passing `dimension` on the
# embed call AND creating the Pinecone index at 384. A mismatch is silent (working-but-wrong).
EMBED_MODEL: str = "llama-text-embed-v2"
EMBED_DIM: int = 384
EMBED_METRIC: str = "cosine"

# --- Pinecone index (M1.2-01) — production vector store at the locked dimension ---------
PINECONE_INDEX: str = "portfolio-rag"
PINECONE_CLOUD: str = "aws"
PINECONE_REGION: str = "us-east-1"  # Pinecone Starter free-tier constraint

# --- Local vector store (Chroma, Phase-1 dev) ------------------------------------------
CHROMA_PATH: str = ".chroma"
CHROMA_COLLECTION: str = "portfolio"

# --- Vector store backend selection (M4.2-01) -----------------------------------------
# Selects only the STORE, not the embedding: "chroma" = local Chroma (Phase-1/2 dev),
# "pinecone" = hosted Pinecone index (Phase-3 prod). Embeddings are Pinecone Inference either way
# (EMBED_MODEL above). Scores are normalised to cosine similarity (higher=better) in both, so the
# RELEVANCE_THRESHOLD travels unchanged across the swap. Prod sets VECTOR_STORE=pinecone in .env.
VECTOR_STORE: str = os.environ.get("VECTOR_STORE", "chroma").strip().lower()

# --- Query pipeline (Layer 2) ----------------------------------------------------------
TOP_K: int = 4  # retrieved chunks per query (tunable knob)
# Subject of the corpus, in the third person. Used by `query.normalise` to rewrite second-person
# questions ("Are you open to work?") before embedding — the corpus never says "you", so an
# un-rewritten second-person question embeds ~0.10-0.23 lower and false-refuses at the gate.
SUBJECT_NAME: str = "Nic"
# Relevance-gate threshold (cosine similarity, higher-is-better). The gate is measured against
# OFF-TOPIC / injection refuses only (its real job); the five unanswerable-*about-Nic* questions
# clear it by design and the prompt-side decline (M2.3-01) backstops that middle. Re-derive with
# `python -m query.calibrate` (run it against BOTH stores — the value must hold unchanged for each).
#
# [2026-07-01, Bug-Fixes] 0.375 -> 0.34. Casually-typed questions were added to the eval set;
#   "What are nics salary expectations" (informal "nics", no "?") embeds at 0.368 and the 0.375 gate
#   false-refused it before the LLM was ever called. 0.34 sat just below the then-lowest
#   should-answer (0.350, "when can nic start"), with off-topic topping out at 0.318.
#
# [2026-07-08, Bug-Fixes] 0.34 -> 0.325. SUPERSEDES the above (its reasoning still holds; only the
#   eval set grew). Second-person questions were added to the eval set after the live hero chip
#   "Are you open to work?" was found never reaching the LLM (0.319 vs the 0.34 gate — the corpus is
#   entirely third-person, so "you" has no anchor to Nic). `query.normalise` now rewrites those for
#   embedding, which lifts them clear; but the cohort also surfaced "Do you know React?"
#   -> "Does Nic know React?" at 0.335 (Chroma) / 0.338 (Pinecone) — a genuine should-answer sitting
#   under the old gate. Cross-store safe window is 0.318 < T <= 0.335 (Chroma binds both ends):
#     Chroma  : lowest should-answer 0.335, highest off-topic 0.318 (recommends 0.325)
#     Pinecone: lowest should-answer 0.338, highest off-topic 0.314 (recommends 0.328)
#   Take the conservative 0.325 so ONE value travels across the swap. Clean gap + 0 off-topic leaks
#   on both. The 0.007 margin above "Recommend a good restaurant in London." (0.318) is tight
#   because that question shares "London" with the corpus; the asymmetry is deliberate — a
#   false-refuse is a visibly broken widget, while a false-pass merely costs one LLM call and is
#   caught by the prompt-side decline (whose sources `pipeline.resolve_sources` then suppresses).
RELEVANCE_THRESHOLD: float = 0.325

# --- Generation (Layer 2, Stage 4) — Claude Haiku 4.5 via the Anthropic Messages API ---
GEN_MODEL: str = "claude-haiku-4-5"  # bare alias; grounded extractive QA — smallest model is plenty
GEN_TEMPERATURE: float = 0.2  # low — faithful, grounded; reduces drift/hallucination
GEN_MAX_TOKENS: int = 400  # caps answer length, cost, latency
GEN_TIMEOUT_S: float = 20.0  # request timeout; on any error we surface a graceful fallback

# --- Serving / API (Layer 2 — M2.4: FastAPI POST /v1/ask) ------------------------------
MAX_QUESTION_CHARS: int = 500  # cap doubles as a cheap abuse/cost guard
RATE_LIMIT_PER_MIN: int = 30  # app-level backstop; edge limits tuned at M4.1 (Cloudflare)
# CORS allowlist: local dev origin always; production site origin added once known (env).
# Dev origins: BOTH spellings of the loopback — a browser on http://127.0.0.1:3000 sends that as
# its Origin, which is a *different* origin to http://localhost:3000 as far as CORS is concerned, so
# listing only one blocks local testing on the other with a silent CORS wall (the M2.4 CORS trap).
CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"] + (
    [os.environ["PROD_SITE_ORIGIN"]] if os.environ.get("PROD_SITE_ORIGIN") else []
)

# --- Secrets / ids (from .env; server-side only) ---------------------------------------
PINECONE_API_KEY: str | None = os.environ.get("PINECONE_API_KEY")
ANTHROPIC_API_KEY: str | None = os.environ.get("ANTHROPIC_API_KEY")
NOTION_TOKEN: str | None = os.environ.get("NOTION_TOKEN")
PORTFOLIO_PARENT_PAGE_ID: str | None = os.environ.get("PORTFOLIO_PARENT_PAGE_ID")
