<<<<<<< HEAD
from pathlib import Path

# from pypdf import PdfReader
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_qdrant import FastEmbedSparse, QdrantVectorStore, RetrievalMode
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client.models import Distance, SparseVectorParams, VectorParams

from app.core.config import get_embeddings, get_qdrant_client, get_settings
from app.rag.cleaning import remove_internal


def load(path: Path) -> list[Document]:
    return PyPDFLoader(path).load()


def ingest(path: str | None = None) -> int:
    settings = get_settings()

    # 1. Load
    file = Path(path or settings.data_path)
    documents = load(file)

    # Clean: drop staff-only sections before anything is indexed
    for doc in documents:
        doc.page_content = remove_internal(doc.page_content)

    # 2. Chunk
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", " ", ""],
    )
    chunks = text_splitter.split_documents(documents)
    if not chunks:
        raise ValueError(f"No text found in {file}")

    # 3. Embed: check the model works before the old collection is deleted
    embed = get_embeddings(settings)

    actual_dim = len(embed.embed_query("dimension check"))
    if actual_dim != settings.embed_dim:
        raise ValueError(
            f"RAG_EMBED_DIM is {settings.embed_dim}, "
            f"but {settings.embed_model} returns {actual_dim} dimensions"
        )

    # 4. Store
    client = get_qdrant_client(settings)

    try:
        if client.collection_exists(settings.collection_name):
            client.delete_collection(settings.collection_name)

        client.create_collection(
            collection_name=settings.collection_name,
            vectors_config={
                "dense": VectorParams(size=settings.embed_dim, distance=Distance.COSINE)
            },
            sparse_vectors_config={"sparse": SparseVectorParams()},
=======
#Indexing
#1: Load, 2: Chunks, 3: Embed, 4: Store

# from pypdf import PdfReader
import re
from pathlib import Path
from langchain_core.documents import Document

from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_qdrant import QdrantVectorStore, RetrievalMode, FastEmbedSparse
from qdrant_client.models import Distance, VectorParams, SparseVectorParams
from app.core.config import get_settings, get_embeddings, get_qdrant_client


def load(path: Path) -> list[Document]:
    return PyPDFLoader(file_path=path).load()     #PyPDF List of documents bnata hai

def ingest() -> int:
    settings = get_settings()

    #1: Load
    file = Path(settings.data_path)
    if not file.exists():
        raise FileNotFoundError(f"File not found: {file}")
    docs = load(path=file)

    #2: Chunks
    splitter = RecursiveCharacterTextSplitter(
        chunk_size = settings.chunk_size,
        chunk_overlap = settings.chunk_overlap,
        separators = ["\n\n", "\n", " ", ""]
    )

    chunks = splitter.split_documents(docs)

    #3: Embed
    embed = get_embeddings(settings)

    #4: Store
    client = get_qdrant_client(settings)
        # path= settings.qdrant_path
        # )

    try:
        if client.collection_exists(collection_name=settings.collection):
            client.delete_collection(collection_name=settings.collection)

        client.create_collection(
            collection_name=settings.collection,
            vectors_config=VectorParams(
                size=settings.embed_dim,
                distance=Distance.COSINE
            )
>>>>>>> d85e069b7760fac2c1aa75b48a0385d6e724d250
        )

        vector_store = QdrantVectorStore(
            client=client,
<<<<<<< HEAD
            collection_name=settings.collection_name,
            embedding=embed,
            sparse_embedding=FastEmbedSparse(model_name="Qdrant/bm25"),
            retrieval_mode=RetrievalMode.HYBRID,
            vector_name="dense",
            sparse_vector_name="sparse",
        )
        vector_store.add_documents(chunks)
    finally:
=======
            collection_name=settings.collection,
            embedding=embed
        )

        vector_store.add_documents(chunks)
        print(f"Successfully indexed {len(chunks)} chunks.")

        count = client.count(
            collection_name = settings.collection,
            exact = True
        ).count
        
    # except:
    #     pass
    finally: 
>>>>>>> d85e069b7760fac2c1aa75b48a0385d6e724d250
        client.close()

    return len(chunks)

<<<<<<< HEAD

if __name__ == "__main__":
    print(ingest(), "chunks indexed")

# cd api
# uv run python -m app.services.ingestion
=======
if __name__ == "__main__":
    print(ingest(), "chunk indexed!")
>>>>>>> d85e069b7760fac2c1aa75b48a0385d6e724d250
