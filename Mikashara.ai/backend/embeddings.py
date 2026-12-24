# backend/embeddings.py
from chromadb import Client, Collection
import numpy as np

def initialize_embedding_store():
    client = Client()
    collection = client.get_or_create_collection(name="embeddings")
    return collection

def embed_text(text: str) -> np.ndarray:
    # Implement text embedding logic here (using a pre-trained model)
    # For simplicity, we'll use a mock embedding
    embedding = np.random.rand(128)
    return embedding

def store_embedding(embedding: np.ndarray, document_id: int, page_number: int):
    collection = initialize_embedding_store()
    collection.add(
        embeddings=[embedding],
        metadatas={"document_id": document_id, "page_number": page_number}
    )

# Example usage:
text = "This is an example text for embedding."
embedding = embed_text(text)
store_embedding(embedding, document_id=1, page_number=1)
