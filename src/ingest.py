import os
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import PROJECT_ROOT, VECTOR_STORE_ENV_VARS, get_vector_store, require_env


def resolve_pdf_path() -> Path:
    path = Path(os.getenv("PDF_PATH"))
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(f"PDF não encontrado: {path}")
    return path


def ingest_pdf():
    require_env(*VECTOR_STORE_ENV_VARS, "PDF_PATH")
    pdf_path = resolve_pdf_path()

    # 1. Carregamento: um Document por página do PDF.
    docs = PyPDFLoader(str(pdf_path)).load()
    print(f"PDF carregado: {len(docs)} páginas")

    # 2. Split: chunks de 1000 caracteres com overlap de 150 (requisito do desafio).
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_documents(docs)
    if not chunks:
        raise RuntimeError("Nenhum conteúdo extraído do PDF.")
    print(f"Chunks gerados: {len(chunks)}")

    # Mantém só metadados úteis (o PDF exportado traz campos vazios/irrelevantes).
    for chunk in chunks:
        chunk.metadata = {
            "source": pdf_path.name,
            "page": chunk.metadata.get("page"),
        }

    # 3. Embeddings + armazenamento no pgVector.
    # Recria a collection a cada ingestão para evitar chunks duplicados.
    store = get_vector_store(pre_delete_collection=True)

    ids = [f"chunk-{i}" for i in range(len(chunks))]
    store.add_documents(chunks, ids=ids)

    print(f"Ingestão concluída: {len(chunks)} chunks salvos na collection "
          f"'{os.getenv('PG_VECTOR_COLLECTION_NAME')}'.")


if __name__ == "__main__":
    ingest_pdf()
