"""Frozen local model artifacts and generation limits."""

LLM = "qwen2.5:3b"
DIGEST = "357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b"
ENCODER = "BAAI/bge-small-en-v1.5"
RERANKER = "cross-encoder/ms-marco-MiniLM-L6-v2"
REVISIONS = {
    ENCODER: "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
    RERANKER: "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}
DIMENSIONS = 384
OPTIONS = {"temperature": 0, "num_ctx": 2048, "num_predict": 96}
