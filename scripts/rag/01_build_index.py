import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from llama_index.core import SimpleDirectoryReader, VectorStoreIndex, StorageContext, Settings
from llama_index.vector_stores.postgres import PGVectorStore
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.llms.ollama import Ollama
import psycopg2

# ── Configuration ─────────────────────────────────────────────
DB_HOST     = "127.0.0.1"
DB_PORT     = 5433
DB_NAME     = "smartgridx"
DB_USER     = "smartgrid"
DB_PASSWORD = "smartgrid"
DOCS_PATH   = "data/documents"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"  # 130MB, runs on CPU, no API key
OLLAMA_MODEL = "llama3.2:3b"

def setup_pgvector_table():
    """
    Create the table that stores document embeddings.
    pgvector stores each chunk as a vector alongside its text and metadata.
    """
    print("Setting up pgvector table...")
    conn = psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME,
        user=DB_USER, password=DB_PASSWORD
    )
    conn.autocommit = True
    cur = conn.cursor()

    # Drop existing table so we can rebuild cleanly
    cur.execute("DROP TABLE IF EXISTS document_embeddings;")

    # pgvector table — LlamaIndex manages this schema
    # The vector dimension must match the embedding model output
    # BAAI/bge-small-en-v1.5 outputs 384-dimensional vectors
    cur.execute("""
        CREATE TABLE IF NOT EXISTS document_embeddings (
            id          bigserial PRIMARY KEY,
            text        text,
            metadata_   json,
            node_id     varchar,
            embedding   vector(384)
        );
    """)

    # Index for fast similarity search
    cur.execute("""
        CREATE INDEX IF NOT EXISTS idx_doc_embeddings_vector
        ON document_embeddings
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 10);
    """)

    cur.close()
    conn.close()
    print("  pgvector table ready.")


def build_index():
    print("Configuring embedding model...")
    # Local embedding model — no API key, runs on CPU
    embed_model = HuggingFaceEmbedding(
        model_name=EMBED_MODEL,
        cache_folder="models/embeddings"
    )

    print("Configuring LLM...")
    llm = Ollama(
        model=OLLAMA_MODEL,
        request_timeout=120.0,
        base_url="http://127.0.0.1:11434"
    )

    # Set global defaults for LlamaIndex
    Settings.embed_model = embed_model
    Settings.llm         = llm
    Settings.chunk_size  = 512    # characters per chunk
    Settings.chunk_overlap = 50   # overlap between chunks for context continuity

    print(f"Loading documents from {DOCS_PATH}...")
    documents = SimpleDirectoryReader(DOCS_PATH).load_data()
    print(f"  Loaded {len(documents)} documents")
    for doc in documents:
        print(f"    {doc.metadata.get('file_name', 'unknown')}")

    print("Connecting to pgvector store...")
    vector_store = PGVectorStore.from_params(
        host=DB_HOST,
        port=str(DB_PORT),
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        table_name="document_embeddings",
        embed_dim=384,
    )

    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    print("Building index — embedding all document chunks...")
    print("  (downloading BAAI/bge-small-en-v1.5 on first run ~130MB)")
    index = VectorStoreIndex.from_documents(
        documents,
        storage_context=storage_context,
        show_progress=True,
    )

    print("\nIndex built successfully.")
    return index


def verify_index():
    """Quick test — retrieve chunks for a sample query."""
    print("\nVerifying index with test query...")

    embed_model = HuggingFaceEmbedding(
        model_name=EMBED_MODEL,
        cache_folder="models/embeddings"
    )
    Settings.embed_model = embed_model
    Settings.llm = Ollama(model=OLLAMA_MODEL, base_url="http://127.0.0.1:11434")

    vector_store = PGVectorStore.from_params(
        host=DB_HOST,
        port=str(DB_PORT),
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        table_name="document_embeddings",
        embed_dim=384,
    )

    index = VectorStoreIndex.from_vector_store(vector_store)
    retriever = index.as_retriever(similarity_top_k=3)

    test_query = "what should I do when overload risk is above 90%?"
    nodes = retriever.retrieve(test_query)

    print(f"\n  Query: '{test_query}'")
    print(f"  Retrieved {len(nodes)} chunks:\n")
    for i, node in enumerate(nodes, 1):
        source = node.metadata.get("file_name", "unknown")
        score  = node.score if node.score else 0
        print(f"  [{i}] Source: {source} (similarity: {score:.3f})")
        print(f"      {node.text[:200]}...")
        print()


if __name__ == "__main__":
    setup_pgvector_table()
    build_index()
    verify_index()
    print("Step 5 complete — RAG index ready.")