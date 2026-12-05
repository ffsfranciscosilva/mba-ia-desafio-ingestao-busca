import os

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_postgres import PGVector

load_dotenv()

PROMPT_TEMPLATE = """
CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""

TOP_K = 10

REQUIRED_ENV_VARS = [
    "OPENAI_API_KEY",
    "OPENAI_EMBEDDING_MODEL",
    "OPENAI_LLM_MODEL",
    "DATABASE_URL",
    "PG_VECTOR_COLLECTION_NAME",
]


def get_vector_store() -> PGVector:
    return PGVector(
        embeddings=OpenAIEmbeddings(model=os.getenv("OPENAI_EMBEDDING_MODEL")),
        collection_name=os.getenv("PG_VECTOR_COLLECTION_NAME"),
        connection=os.getenv("DATABASE_URL"),
        use_jsonb=True,
    )


def build_context(store: PGVector, question: str) -> str:
    # Vetoriza a pergunta e busca os k chunks mais próximos (menor distância).
    results = store.similarity_search_with_score(question, k=TOP_K)
    return "\n\n".join(doc.page_content for doc, _ in results)


def search_prompt(question=None):
    """Monta a chain de RAG.

    Sem `question`, retorna a chain (Runnable que recebe a pergunta e devolve a
    resposta em texto). Com `question`, já executa e retorna a resposta.
    Retorna None se a inicialização falhar.
    """
    missing = [var for var in REQUIRED_ENV_VARS if not os.getenv(var)]
    if missing:
        print(f"Variáveis de ambiente não definidas: {', '.join(missing)}")
        return None

    try:
        store = get_vector_store()
        # temperature=0 deixa a resposta determinística em modelos que aceitam o
        # parâmetro; nos modelos gpt-5* o langchain-openai o ignora (só aceitam 1).
        llm = ChatOpenAI(model=os.getenv("OPENAI_LLM_MODEL"), temperature=0)
    except Exception as e:
        print(f"Erro ao inicializar a busca: {e}")
        return None

    prompt = PromptTemplate.from_template(PROMPT_TEMPLATE)

    chain = (
        RunnableLambda(lambda q: {"contexto": build_context(store, q), "pergunta": q})
        | prompt
        | llm
        | StrOutputParser()
    )

    if question is not None:
        return chain.invoke(question)
    return chain
