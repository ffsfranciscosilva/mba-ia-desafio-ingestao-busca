# AGENTS.md

MBA in AI challenge (Full Cycle): RAG over `document.pdf` using LangChain, OpenAI and PostgreSQL + pgVector. A CLI answers **only** from the PDF's content.

## Layout

- `src/config.py`: loads `.env` from the project root and provides `require_env()` and `get_vector_store()`, the single place where `PGVector` is built (shared by ingest and search).
- `src/ingest.py`: loads the PDF, splits it into chunks, embeds them and stores them. Each run recreates the collection.
- `src/search.py`: `search_prompt()` returns the RAG chain. It returns the answer if given a `question`, or `None` if setup fails.
- `src/chat.py`: interactive CLI loop.
- `.env`: secrets and config, gitignored. Never commit it; `.env.example` is the template.

## Run

```bash
pip install -r requirements.txt   # first time, inside venv
docker compose up -d              # Postgres (postgres_rag, port 5432)
python src/ingest.py              # expect 67 chunks
python src/chat.py
```

Quick check: `cd src && ../venv/bin/python -c "from search import search_prompt; print(search_prompt('Qual o faturamento da Alfa Energia S.A.?'))"`

## Stop

- Chat: `sair`/`exit`/`quit`, Ctrl+C or Ctrl+D.
- DB: `docker compose down` keeps the data; `docker compose down -v` wipes it, so re-run `ingest.py` afterwards.

## Fixed by the challenge (do not change)

- 1000-char chunks with 150 overlap; `similarity_search_with_score(query, k=10)`.
- The `PROMPT_TEMPLATE` text in `src/search.py`.
- `docker-compose.yml` and the required file structure.

## Notes

- Models come from `.env` (`OPENAI_EMBEDDING_MODEL`, `OPENAI_LLM_MODEL`). `gpt-5*` models ignore `temperature=0`.
- `bootstrap_vector_ext` doesn't create the `vector` extension; `PGVector` creates it on connect.
- Aggregate questions (counts, sums) are incomplete with k=10; see README.

## Conventions

- Commit messages in Portuguese, Conventional Commits (`feat:`, `docs:`, `refactor:`).
- Work on `develop` and merge into `main` via PR on the fork (`origin`). `upstream` is the original Full Cycle repo.
