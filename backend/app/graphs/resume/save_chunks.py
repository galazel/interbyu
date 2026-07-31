from langchain_qdrant import QdrantVectorStore
from langchain_huggingface import HuggingFaceEmbeddings

from app.helpers.qdrant import client
from app.graphs.resume.resume_state import ApplicantState

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vectorstore = QdrantVectorStore(
    client=client,
    collection_name="resumes",
    embedding=embeddings,
)

def save_document(state: ApplicantState):

    vectorstore.add_documents(state["chunks"])

    return {
        "vectorstore": vectorstore
    }