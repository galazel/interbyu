from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings

from app.graphs.resume_analyze.application_state import ApplicantState

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

def save_document(state: ApplicantState):

    vectorstore = FAISS.from_documents(
        state["chunks"],
        embeddings
    )

    return {
        "vectorstore": vectorstore
    }