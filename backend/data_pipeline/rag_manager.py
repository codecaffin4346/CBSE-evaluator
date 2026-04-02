import os
import chromadb
from chromadb.utils import embedding_functions
import json

# Absolute paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "vector_db")

class RAGManager:
    def __init__(self, collection_name="ncert_knowledge"):
        # Local persistent client
        self.client = chromadb.PersistentClient(path=DB_PATH)
        
        # Use a local embedding function (default is sentence-transformers)
        self.embed_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        
        self.collection = self.client.get_or_create_collection(
            name=collection_name, 
            embedding_function=self.embed_fn
        )

    def add_chapter_content(self, grade, subject, chapter_name, content):
        """Indexes chapter content in chunks for semantic search."""
        # Chunks for retrieval (approx 500-1000 chars)
        chunks = [content[i:i + 1000] for i in range(0, len(content), 800)]
        
        ids = [f"{grade}_{subject}_{chapter_name}_{i}" for i in range(len(chunks))]
        metadatas = [{"grade": grade, "subject": subject, "chapter": chapter_name} for _ in chunks]
        
        self.collection.add(
            ids=ids,
            documents=chunks,
            metadatas=metadatas
        )
        print(f"[RAG] Indexed {len(chunks)} chunks for {chapter_name}")

    def query(self, grade, subject, question_text, n_results=3):
        """Retrieves most relevant NCERT context for a given question."""
        results = self.collection.query(
            query_texts=[question_text],
            n_results=n_results,
            where={"$and": [{"grade": grade}, {"subject": subject}]}
        )
        # Flatten documents
        context = "\n\n".join(results['documents'][0]) if results['documents'] else ""
        return context

if __name__ == "__main__":
    # Test
    manager = RAGManager()
    # manager.add_chapter_content("10", "Science", "Chemical Reactions", "...")
    # print(manager.query("10", "Science", "What happens to magnesium ribbon?"))
