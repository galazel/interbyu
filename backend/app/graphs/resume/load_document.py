from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document

from app.graphs.resume.resume_state import ResumeState


class UnsupportedResumeFormat(ValueError):
    """Raised when the uploaded resume is not a PDF or DOCX."""


def _load_docx(path: str, filename: str) -> list[Document]:
    """Extract text from a .docx, including table cells.

    Many resumes lay out their content in tables, so paragraphs alone would
    silently drop most of the document.
    """
    from docx import Document as DocxDocument

    docx = DocxDocument(path)

    parts = [p.text for p in docx.paragraphs if p.text.strip()]

    for table in docx.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    return [
        Document(
            page_content="\n".join(parts),
            metadata={"source": filename, "format": "docx"},
        )
    ]


def load_document(state: ResumeState) -> dict:
    """Load the uploaded resume into LangChain documents.

    The caller owns the temp file's lifecycle; this node only reads it.
    """
    path = state["resume_path"]
    filename = state.get("resume_filename") or Path(path).name

    suffix = Path(filename).suffix.lower()

    if suffix == ".pdf":
        documents = PyPDFLoader(path).load()
        for document in documents:
            document.metadata.setdefault("source", filename)
            document.metadata["format"] = "pdf"
    elif suffix in (".docx", ".doc"):
        documents = _load_docx(path, filename)
    else:
        raise UnsupportedResumeFormat(
            f"Unsupported resume format '{suffix or filename}'. Upload a PDF or DOCX."
        )

    if not any(document.page_content.strip() for document in documents):
        raise UnsupportedResumeFormat(
            "No readable text found in the resume. "
            "Scanned or image-only documents are not supported yet."
        )

    return {"documents": documents}
