from llama_index.core import VectorStoreIndex, Settings
from llama_index.vector_stores.postgres import PGVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.ollama import Ollama
from typing import List, Dict, Any

DB_HOST      = "127.0.0.1"
DB_PORT      = 5433
DB_NAME      = "smartgridx"
DB_USER      = "smartgrid"
DB_PASSWORD  = "smartgrid"
EMBED_MODEL  = "BAAI/bge-small-en-v1.5"
OLLAMA_MODEL = "llama3.2:3b"
EMBED_CACHE  = "models/embeddings"

_index       = None
_initialized = False


def init_copilot():
    global _index, _initialized
    if _initialized:
        return

    print("Initializing copilot RAG pipeline...")

    embed_model = HuggingFaceEmbedding(
        model_name=EMBED_MODEL,
        cache_folder=EMBED_CACHE
    )

    llm = Ollama(
        model=OLLAMA_MODEL,
        request_timeout=120.0,
        base_url="http://127.0.0.1:11434",
        context_window=2048,
        additional_kwargs={"num_ctx": 2048}
    )

    Settings.embed_model  = embed_model
    Settings.llm          = llm
    Settings.chunk_size   = 512
    Settings.chunk_overlap = 50

    vector_store = PGVectorStore.from_params(
        host=DB_HOST,
        port=str(DB_PORT),
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        table_name="document_embeddings",
        embed_dim=384,
    )

    _index       = VectorStoreIndex.from_vector_store(vector_store)
    _initialized = True
    print("  Copilot RAG pipeline ready.")


def build_prompt(
    question: str,
    predicted_mw: float = None,
    overload_prob: float = None,
    top_shap_features: List[Dict[str, Any]] = None,
    retrieved_context: str = ""
) -> str:
    prediction_context = ""
    if predicted_mw or overload_prob is not None:
        prediction_context = f"""
CURRENT GRID STATUS:
- Predicted demand: {predicted_mw:,.0f} MW
- Overload probability: {overload_prob:.1f}%
- Overload risk: {"HIGH" if overload_prob > 50 else "MODERATE" if overload_prob > 30 else "LOW"}
"""

    shap_context = ""
    if top_shap_features:
        shap_lines = []
        for f in top_shap_features[:3]:
            direction = "increasing" if f["shap_value"] > 0 else "decreasing"
            shap_lines.append(
                f"  - {f['feature']} is {direction} demand "
                f"by {abs(f['shap_value']):.0f} MW"
            )
        shap_context = "KEY DEMAND DRIVERS:\n" + "\n".join(shap_lines)

    prompt = f"""You are an AI assistant for electrical grid operators.
Your role is to provide clear, actionable operational guidance based on
the grid operations manuals and current grid conditions.

Always be specific and practical. Reference the operational procedures
from the provided context. If you are unsure, say so clearly.
Do not invent procedures that are not in the provided context.

{prediction_context}
{shap_context}

RELEVANT OPERATIONAL PROCEDURES:
{retrieved_context}

OPERATOR QUESTION: {question}

Provide a clear, structured response with:
1. Immediate assessment of the situation
2. Recommended actions in priority order
3. Any thresholds or timeframes to monitor

Response:"""

    return prompt


def ask_copilot(
    question: str,
    predicted_mw: float = None,
    overload_prob: float = None,
    top_shap_features: List[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    global _index, _initialized

    if not _initialized or _index is None:
        return {
            "answer": "Copilot is initializing. Please try again in a moment.",
            "sources": [],
            "retrieved_chunks": 0
        }

    retriever = _index.as_retriever(similarity_top_k=3)
    nodes     = retriever.retrieve(question)

    retrieved_context = ""
    sources = []
    for i, node in enumerate(nodes, 1):
        source = node.metadata.get("file_name", "unknown")
        sources.append(source)
        retrieved_context += f"\n[Source: {source}]\n{node.text}\n"

    prompt = build_prompt(
        question=question,
        predicted_mw=predicted_mw,
        overload_prob=overload_prob,
        top_shap_features=top_shap_features,
        retrieved_context=retrieved_context
    )

    llm      = Settings.llm
    response = llm.complete(prompt)

    return {
        "answer":           str(response),
        "sources":          list(set(sources)),
        "retrieved_chunks": len(nodes)
    }