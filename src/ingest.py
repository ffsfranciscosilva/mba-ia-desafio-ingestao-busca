import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_openai import OpenAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

PDF_PATH = os.getenv("PDF_PATH")

# Raiz do projeto: permite rodar o script de qualquer diretório.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_ENV_VARS = [
    "OPENAI_API_KEY",
    "OPENAI_EMBEDDING_MODEL",
    "DATABASE_URL",
    "PG_VECTOR_COLLECTION_NAME",
    "PDF_PATH",
]


def check_env():
    missing = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
    if missing:
        raise RuntimeError(f"Variáveis de ambiente não definidas: {', '.join(missing)}")


def resolve_pdf_path() -> Path:
    path = Path(PDF_PATH)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    if not path.exists():
        raise FileNotFoundError(f"PDF não encontrado: {path}")
    return path


def ingest_pdf():
    check_env()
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
    embeddings = OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL"))

    store = PGVector(
        embeddings=embeddings,
        collection_name=os.getenv("PG_VECTOR_COLLECTION_NAME"),
        connection=os.getenv("DATABASE_URL"),
        use_jsonb=True,
        # Recria a collection a cada ingestão para evitar chunks duplicados.
        pre_delete_collection=True,
    )

    ids = [f"chunk-{i}" for i in range(len(chunks))]
    store.add_documents(chunks, ids=ids)

    print(f"Ingestão concluída: {len(chunks)} chunks salvos na collection "
          f"'{os.getenv('PG_VECTOR_COLLECTION_NAME')}'.")


if __name__ == "__main__":
    ingest_pdf()
