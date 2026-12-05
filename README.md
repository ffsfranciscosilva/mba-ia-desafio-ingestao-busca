# 🔎 RAG com LangChain + pgVector

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-0.3-1C3C3C?logo=langchain&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-embeddings%20%2B%20LLM-412991?logo=openai&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgVector-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

> Desafio técnico do **MBA em IA da Full Cycle**: ingestão de um PDF em um banco vetorial e um chat no terminal que responde **somente** com base no conteúdo do documento.

Neste projeto eu construí um pipeline de RAG (Retrieval-Augmented Generation) completo. O PDF é dividido em chunks, vetorizado com a OpenAI e armazenado no PostgreSQL com pgVector. A cada pergunta, o sistema busca os trechos mais relevantes e pede à LLM uma resposta restrita a eles. Quando a informação não está no documento, o sistema responde que não sabe e não inventa.

```
PERGUNTA: Qual o faturamento da Alfa Energia S.A.?
RESPOSTA: R$ 722.875.391,46

PERGUNTA: Qual é a capital da França?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

## 🏗️ Arquitetura

```mermaid
flowchart LR
    subgraph Ingestão ["Ingestão · ingest.py"]
        A[document.pdf] --> B[PyPDFLoader]
        B --> C["Chunks<br/>1000 / overlap 150"]
        C --> D[OpenAI Embeddings]
    end
    D --> E[(PostgreSQL<br/>+ pgVector)]
    subgraph Busca ["Busca · search.py + chat.py"]
        F[Pergunta] --> G["Busca semântica<br/>k = 10"]
        G --> H[Prompt com contexto]
        H --> I[ChatOpenAI]
        I --> J[Resposta]
    end
    E --> G
```

| Arquivo | Responsabilidade |
|---|---|
| `src/config.py` | Carrega o `.env`, valida as variáveis e cria o `PGVector`. É usado pela ingestão e pela busca, o que garante o mesmo modelo de embeddings e a mesma collection nos dois lados |
| `src/ingest.py` | Lê o PDF, divide em chunks, gera os embeddings e grava no pgVector |
| `src/search.py` | Monta a chain de RAG com LCEL: busca k=10 → prompt → LLM → texto |
| `src/chat.py` | CLI interativa de perguntas e respostas |

## 🚀 Como executar

**Pré-requisitos:** Python 3.12+, Docker com Docker Compose e uma API key da OpenAI.

```bash
# 1. Clonar e preparar o ambiente
git clone https://github.com/ffsfranciscosilva/mba-ia-desafio-ingestao-busca.git
cd mba-ia-desafio-ingestao-busca
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Configurar as variáveis (preencha a OPENAI_API_KEY e os demais valores)
cp .env.example .env

# 3. Subir o banco
docker compose up -d

# 4. Ingerir o PDF
python src/ingest.py

# 5. Conversar com o documento
python src/chat.py
```

Para sair do chat, digite `sair` (ou `exit`/`quit`), ou use Ctrl+C / Ctrl+D. Para parar o banco, use `docker compose down`; `docker compose down -v` também apaga os dados.

<details>
<summary><b>⚙️ Variáveis de ambiente</b></summary>

| Variável | Exemplo | Descrição |
|---|---|---|
| `OPENAI_API_KEY` | `sk-...` | Chave da OpenAI |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Modelo de embeddings (vetores de 1536 dimensões) |
| `OPENAI_LLM_MODEL` | `gpt-5-nano` | Modelo de chat que gera as respostas |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/rag` | Conexão com o Postgres (driver psycopg 3) |
| `PG_VECTOR_COLLECTION_NAME` | `documento_pdf` | Collection onde os vetores são salvos |
| `PDF_PATH` | `document.pdf` | Caminho do PDF (relativo à raiz ou absoluto) |

As variáveis `GOOGLE_*` do template não são usadas nesta implementação.
</details>

<details>
<summary><b>📥 Saída esperada da ingestão</b></summary>

```
PDF carregado: 34 páginas
Chunks gerados: 67
Ingestão concluída: 67 chunks salvos na collection 'documento_pdf'.
```

Na primeira execução aparece a mensagem `Collection not found`. É um aviso da biblioteca e pode ser ignorado.
</details>

## 🧭 Decisões que tomei

- **Ingestão idempotente:** cada execução apaga e recria a collection (`pre_delete_collection=True`). Rodar a ingestão duas vezes não duplica chunks, e chunks duplicados poluiriam a busca.
- **Configuração em um único lugar:** a ingestão e a busca precisam usar exatamente o mesmo modelo de embeddings e a mesma collection. Se um lado mudar e o outro não, a busca devolve resultados ruins sem dar nenhum erro. Por isso a criação do `PGVector` fica só em `src/config.py`.
- **Modelos no `.env`:** nenhum modelo fica fixo no código. Trocar de modelo não exige mexer nos scripts.
- **Sem corte por score:** uso `similarity_search_with_score`, como pede o desafio, mas não descarto resultados pela pontuação. Quem recusa perguntas fora do contexto é o prompt.
- **Chat resiliente:** uma falha de rede ou da API durante uma pergunta mostra o erro e o chat continua. Problemas de configuração, como variável ausente ou banco fora do ar, aparecem antes de o chat começar.
- **Metadados enxutos:** cada chunk guarda só `source` e `page`. O PDF, exportado do Google Sheets, trazia campos vazios.

## 💡 O que aprendi

- **O RAG é ótimo para perguntas pontuais e fraco para agregações.** Perguntei *"Quantas empresas foram fundadas em 1931?"* e a resposta foi **3**. Contei direto no PDF e são **13**. Com `k=10`, só 10 dos 67 chunks (cerca de 15% do documento) chegam à LLM. O modelo conta corretamente o que recebe, mas não sabe que faltou parte do documento. Esse limite vem da arquitetura, não de um bug, e é uma das coisas mais importantes que levo deste projeto.
- **Conferir o comportamento da biblioteca em vez de supor.** Lendo o código do `langchain-openai`, descobri que os modelos `gpt-5*` só aceitam `temperature=1`, e que a biblioteca **descarta silenciosamente** o `temperature=0`. Mantive o parâmetro para o caso de o modelo ser trocado, mas sabendo que hoje ele não tem efeito.
- **Os IDs do `langchain_postgres` são únicos na tabela inteira, não por collection.** Na inserção, um ID repetido sobrescreve o conteúdo do registro existente sem mudar a collection dele. Com uma única collection isso não é problema, mas é um cuidado necessário ao ingerir vários documentos.
- **A dimensão dos vetores depende de como a tabela é criada.** Sem `embedding_length`, a coluna fica como `vector` sem dimensão fixa. Por isso, trocar o modelo de embeddings exige apenas refazer a ingestão.
- **Testar a infraestrutura fornecida.** O container `bootstrap_vector_ext` do `docker-compose.yml` termina com sucesso, mas não cria a extensão `vector`. O projeto funciona porque o `PGVector` executa `CREATE EXTENSION IF NOT EXISTS vector` ao conectar.

## ⚠️ Limitações conhecidas

- Perguntas de agregação (contagens, somas, rankings) podem receber respostas incompletas, como explicado acima.
- Ao trocar `OPENAI_EMBEDDING_MODEL`, é preciso rodar `python src/ingest.py` de novo para revetorizar o documento.

## 🎯 Sobre o desafio

O enunciado pede um software em Python que:

- divida um PDF em chunks de 1000 caracteres com overlap de 150, gere os embeddings e os salve no PostgreSQL + pgVector, usando LangChain;
- receba perguntas pela CLI, busque os 10 trechos mais relevantes (`k=10`) e responda **apenas** com base neles, usando um prompt fixo que recusa perguntas fora do contexto.

O enunciado completo está no [repositório original da Full Cycle](https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca).

## 👨‍💻 Autor

**Francisco Ferreira Silva**, aluno do MBA em IA da Full Cycle.

[![GitHub](https://img.shields.io/badge/GitHub-ffsfranciscosilva-181717?logo=github)](https://github.com/ffsfranciscosilva)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-ffsfranciscosilva-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/ffsfranciscosilva/)
