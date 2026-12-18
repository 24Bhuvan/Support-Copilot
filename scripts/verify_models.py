"""Validate embedding generation, vector retrieval and reranking."""

import json
import sys
from pathlib import Path

import numpy as np
import psycopg
from huggingface_hub import snapshot_download
from sentence_transformers import CrossEncoder, SentenceTransformer

from app.core.config import Settings

MODELS = {
    "BAAI/bge-small-en-v1.5": "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
    "cross-encoder/ms-marco-MiniLM-L6-v2": "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}

EXPECTED_DIMENSION = 384
EXPECTED_INDEX = 1


def main() -> None:
    download = "--download" in sys.argv

    paths = [
        snapshot_download(
            name,
            revision=revision,
            allow_patterns=[
                "*.json",
                "vocab.txt",
                "model.safetensors",
            ],
            local_files_only=not download,
        )
        for name, revision in MODELS.items()
    ]

    if download:
        print("PASS - Model downloads completed")
        return

    settings = Settings()

    query = "How can I track my shipped order?"

    documents = [
        "To reset your password, select Forgot Password on the login page.",
        "Track your shipped order using the tracking link in the shipping email.",
        "Change your profile picture in account settings.",
    ]

    # Load embedding model
    encoder = SentenceTransformer(
        paths[0],
        device="cpu",
    )

    print("PASS - Embedding model loaded")

    # Generate normalized embeddings
    prefix = "Represent this sentence for searching relevant passages: "

    vectors = encoder.encode(
        [prefix + query, *documents],
        normalize_embeddings=True,
    )

    if vectors.shape != (4, EXPECTED_DIMENSION):
        raise ValueError("Unexpected embedding dimensions")

    if not np.isfinite(vectors).all():
        raise ValueError("Invalid embedding values")

    np.testing.assert_allclose(
        np.linalg.norm(vectors, axis=1),
        np.ones(4),
        atol=1e-5,
    )

    print("PASS - Embedding dimensions:", vectors.shape)
    print("PASS - Embedding normalization")

    query_vector = vectors[0]
    document_vectors = vectors[1:]

    # Calculate cosine similarity
    similarity_scores = document_vectors @ query_vector

    print("Cosine similarity:", similarity_scores)

    if not similarity_scores[EXPECTED_INDEX] > max(
        similarity_scores[0],
        similarity_scores[2],
    ):
        raise ValueError("Semantic similarity validation failed")

    print("PASS - Semantic similarity")

    # Load cross-encoder reranker
    reranker = CrossEncoder(
        paths[1],
        device="cpu",
    )

    print("PASS - Reranker loaded")

    pairs = [(query, document) for document in documents]

    reranker_scores = np.asarray(reranker.predict(pairs)).reshape(-1)

    print("Reranker scores:", reranker_scores)

    if reranker_scores.shape != (3,):
        raise ValueError("Unexpected reranker output")

    if not np.isfinite(reranker_scores).all():
        raise ValueError("Invalid reranker values")

    if not reranker_scores[EXPECTED_INDEX] > max(
        reranker_scores[0],
        reranker_scores[2],
    ):
        raise ValueError("Reranking validation failed")

    print("PASS - Relevant passage ranked first")

    # Validate PostgreSQL vector storage and retrieval
    with psycopg.connect(
        settings.database_url.get_secret_value(),
        connect_timeout=settings.db_connect_timeout_seconds,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TEMP TABLE embedding_probe (
                    id INTEGER PRIMARY KEY,
                    embedding VECTOR(384) NOT NULL
                )
                """
            )

            cursor.executemany(
                """
                INSERT INTO embedding_probe (id, embedding)
                VALUES (%s, %s::vector)
                """,
                [
                    (index, json.dumps(vector.tolist()))
                    for index, vector in enumerate(document_vectors)
                ],
            )

            print("PASS - Embeddings inserted into pgvector")

            cursor.execute(
                """
                SELECT
                    id,
                    1 - (embedding <=> %s::vector) AS similarity
                FROM embedding_probe
                ORDER BY similarity DESC, id
                """,
                (json.dumps(query_vector.tolist()),),
            )

            results = cursor.fetchall()

    print("PostgreSQL retrieval results:", results)

    if len(results) != 3:
        raise ValueError("Unexpected retrieval count")

    if results[0][0] != EXPECTED_INDEX:
        raise ValueError("Database retrieval ranking failed")

    print("PASS - pgvector retrieval")

    # Compare NumPy and PostgreSQL similarity calculations
    database_scores = [score for _, score in sorted(results)]

    np.testing.assert_allclose(
        database_scores,
        similarity_scores,
        atol=1e-5,
        rtol=1e-5,
    )

    print("PASS - NumPy and pgvector scores reconciled")

    # Save validation evidence
    report = {
        "models": MODELS,
        "device": "cpu",
        "embedding_dimensions": EXPECTED_DIMENSION,
        "query": query,
        "documents": documents,
        "expected_document_index": EXPECTED_INDEX,
        "cosine_similarity": similarity_scores.tolist(),
        "reranker_scores": reranker_scores.tolist(),
        "pgvector_results": results,
        "embedding_validation": "PASS",
        "reranking_validation": "PASS",
        "database_validation": "PASS",
        "score_reconciliation": "PASS",
    }

    output_path = Path("docs/validation/step_18_models.json")

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8",
    )

    print("Validation report:", output_path)
    print("STEP 18 PASS")


if __name__ == "__main__":
    main()
