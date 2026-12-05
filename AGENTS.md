# AGENTS.md

Desafio do MBA em IA (Full Cycle): RAG que ingere `document.pdf` no PostgreSQL + pgVector e responde perguntas via CLI usando **somente** o conteúdo do PDF.

Stack: Python 3.12, LangChain, OpenAI (embeddings + LLM), PostgreSQL + pgVector via Docker Compose.

## Estrutura

- `src/ingest.py`: carrega o PDF, divide em chunks, gera os embeddings e salva no pgVector. Recria a collection a cada execução (`pre_delete_collection=True`).
- `src/search.py`: `search_prompt()` devolve a chain de RAG (busca k=10, monta o prompt e chama o `ChatOpenAI`). Com `question`, devolve a resposta direto; se a inicialização falhar, devolve `None`.
- `src/chat.py`: CLI em loop (`PERGUNTA:` / `RESPOSTA:`).
- `src/config.py`: carrega o `.env` (pela raiz do projeto), valida as variáveis (`require_env`) e cria o `PGVector` (`get_vector_store`) compartilhado pela ingestão e pela busca. Toda configuração do vector store deve ficar aqui.
- `.env`: configuração e API key. Está no `.gitignore` e nunca deve ser commitado. O template é o `.env.example`.

## Executar

```bash
source venv/bin/activate          # ou use venv/bin/python
pip install -r requirements.txt   # só na primeira vez
docker compose up -d              # sobe o Postgres (container postgres_rag, porta 5432)
python src/ingest.py              # ingestão: 67 chunks na collection do .env
python src/chat.py                # chat interativo
```

Teste rápido sem o chat interativo: `cd src && ../venv/bin/python -c "from search import search_prompt; print(search_prompt('Qual o faturamento da Alfa Energia S.A.?'))"`

## Parar

- Chat: digite `sair` (ou `exit`/`quit`), ou use Ctrl+C / Ctrl+D.
- Banco: `docker compose down` para parar e manter os dados; `docker compose down -v` para parar e **apagar** o volume. Depois de apagar, é preciso rodar `ingest.py` de novo.

## Requisitos fixos do desafio (não alterar)

- Chunks de 1000 caracteres com overlap de 150; busca com `similarity_search_with_score(query, k=10)`.
- O texto do `PROMPT_TEMPLATE` em `src/search.py` é o do enunciado.
- `docker-compose.yml` e a estrutura de arquivos foram fornecidos pelo desafio.

## Observações

- Os modelos vêm do `.env` (`OPENAI_EMBEDDING_MODEL`, `OPENAI_LLM_MODEL`). Os modelos `gpt-5*` ignoram `temperature=0`.
- O container `bootstrap_vector_ext` não cria a extensão `vector`, mas o `PGVector` a cria ao conectar.
- Limitação conhecida: perguntas de agregação (contagens, somas) ficam incompletas com k=10. Está documentado no README.

## Convenções

- Commits em português, no formato Conventional Commits (`feat:`, `docs:`, `fix:`).
- O trabalho é feito na branch `develop`; a `main` recebe as mudanças via PR no fork (`origin`). O `upstream` é o repositório original da Full Cycle.
