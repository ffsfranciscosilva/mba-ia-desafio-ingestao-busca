# Ingestão e Busca Semântica com LangChain e Postgres

Sistema de RAG (Retrieval-Augmented Generation) que ingere um PDF em um banco PostgreSQL com pgVector e responde perguntas via linha de comando usando **somente** o conteúdo do documento.

Implementado com **OpenAI** (embeddings + LLM), **LangChain** e **PostgreSQL + pgVector**.

## Como executar

### Pré-requisitos

- Python 3.12+
- Docker e Docker Compose
- Uma API Key da OpenAI

### 1. Clonar o repositório e criar o ambiente virtual

```bash
git clone <url-do-seu-fork>
cd mba-ia-desafio-ingestao-busca

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurar as variáveis de ambiente

Copie o template e preencha os valores:

```bash
cp .env.example .env
```

| Variável | Exemplo | Descrição |
|---|---|---|
| `OPENAI_API_KEY` | `sk-...` | Sua chave da OpenAI |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Modelo de embeddings (define a dimensão dos vetores: 1536) |
| `OPENAI_LLM_MODEL` | `gpt-5-nano` | Modelo de chat usado para responder |
| `DATABASE_URL` | `postgresql+psycopg://postgres:postgres@localhost:5432/rag` | Conexão com o Postgres (driver psycopg 3) |
| `PG_VECTOR_COLLECTION_NAME` | `documento_pdf` | Nome da collection onde os vetores são salvos |
| `PDF_PATH` | `document.pdf` | Caminho do PDF (relativo à raiz do projeto ou absoluto) |

As variáveis `GOOGLE_*` não são usadas nesta implementação.

### 3. Subir o banco de dados

```bash
docker compose up -d
```

### 4. Executar a ingestão do PDF

```bash
python src/ingest.py
```

Saída esperada:

```
PDF carregado: 34 páginas
Chunks gerados: 67
Ingestão concluída: 67 chunks salvos na collection 'documento_pdf'.
```

A ingestão pode ser executada novamente sem duplicar dados: a collection é apagada e recriada a cada execução. Na primeira execução, a mensagem `Collection not found` é apenas um aviso da biblioteca e pode ser ignorada.

### 5. Rodar o chat

```bash
python src/chat.py
```

```
Faça sua pergunta (digite 'sair' para encerrar):

PERGUNTA: Qual o faturamento da Alfa Energia S.A.?
RESPOSTA: R$ 722.875.391,46

---

PERGUNTA: Qual é a capital da França?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

Para encerrar: digite `sair` (ou `exit`/`quit`), ou pressione Ctrl+C / Ctrl+D.

## Estrutura e funcionamento

| Arquivo | Responsabilidade |
|---|---|
| `src/ingest.py` | Carrega o PDF (`PyPDFLoader`), divide em chunks de 1000 caracteres com overlap de 150 (`RecursiveCharacterTextSplitter`), gera embeddings (`OpenAIEmbeddings`) e salva no pgVector (`PGVector`) |
| `src/search.py` | Monta a chain de RAG: busca os 10 chunks mais relevantes (`similarity_search_with_score(k=10)`), preenche o prompt do desafio e chama o `ChatOpenAI` |
| `src/chat.py` | CLI em loop que recebe perguntas e exibe as respostas |
| `src/config.py` | Configuração compartilhada: carrega o `.env`, valida as variáveis de ambiente e cria o `PGVector` usado tanto pela ingestão quanto pela busca (garante o mesmo modelo de embeddings e a mesma collection nos dois lados) |

Fluxo da chain (LCEL):

```
pergunta → busca k=10 no pgVector → {contexto, pergunta} → PromptTemplate → ChatOpenAI → StrOutputParser → resposta
```

## Decisões de implementação

- **Modelos via `.env`**: nenhum modelo fica fixo no código, para permitir trocar de modelo sem alterar os scripts.
- **Ingestão idempotente**: `pre_delete_collection=True` recria a collection a cada ingestão, evitando chunks duplicados (que poluiriam os resultados da busca).
- **Metadados enxutos**: cada chunk guarda apenas `source` e `page`.
- **`temperature=0`**: torna as respostas determinísticas em modelos que aceitam o parâmetro. Os modelos `gpt-5*` só aceitam `temperature=1`, e nesse caso o `langchain-openai` ignora o valor.
- **Score sem corte**: os scores da busca não são usados como filtro; a recusa de perguntas fora do contexto fica a cargo do prompt.
- **Robustez do chat**: erros de rede/API durante uma pergunta são exibidos sem encerrar o chat; falhas de inicialização (variável ausente, banco fora do ar) são reportadas antes de o chat começar.
- **Extensão `vector`**: o `PGVector` executa `CREATE EXTENSION IF NOT EXISTS vector` ao conectar, então a extensão é criada mesmo que o container `bootstrap_vector_ext` não a crie.

## Limitações conhecidas

- **Perguntas de agregação**: o sistema responde bem a perguntas pontuais (*"Qual o faturamento da empresa X?"*), mas não a perguntas que exigem o documento inteiro, como contagens, somas ou rankings. Com `k=10`, apenas 10 dos 67 chunks (~15% do PDF) chegam ao modelo, e ele responde com base nesse recorte. Exemplo: para *"Quantas empresas foram fundadas em 1931?"* o sistema respondeu **3**, mas o PDF contém **13**. Essa é uma limitação da arquitetura de RAG por similaridade com `k` fixo, não do código.
- **Troca do modelo de embeddings**: modelos diferentes geram vetores de dimensões diferentes, e a busca falha se a pergunta e os chunks forem vetorizados com modelos distintos. Ao trocar `OPENAI_EMBEDDING_MODEL`, execute `python src/ingest.py` novamente: como a collection é recriada a cada ingestão, todos os vetores passam a usar o novo modelo. Para recomeçar do zero, apague o volume do banco (`docker compose down -v`).

---

# Enunciado do desafio

## Objetivo

Você deve entregar um software capaz de:

- Ingestão: Ler um arquivo PDF e salvar suas informações em um banco de dados PostgreSQL com extensão pgVector.
- Busca: Permitir que o usuário faça perguntas via linha de comando (CLI) e receba respostas baseadas apenas no conteúdo do PDF.

## Exemplo no CLI

Faça sua pergunta:

```
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

---

Perguntas fora do contexto:

PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

## Tecnologias obrigatórias

- Linguagem: Python
- Framework: LangChain
- Banco de dados: PostgreSQL + pgVector
- Execução do banco de dados: Docker & Docker Compose (docker-compose fornecido no repositório de exemplo)

## Pacotes recomendados

- Split: `from langchain_text_splitters import RecursiveCharacterTextSplitter`
- Embeddings (OpenAI): `from langchain_openai import OpenAIEmbeddings`
- Embeddings (Gemini): `from langchain_google_genai import GoogleGenerativeAIEmbeddings`
- PDF: `from langchain_community.document_loaders import PyPDFLoader`
- Ingestão: `from langchain_postgres import PGVector`
- Busca: `similarity_search_with_score(query, k=10)`

## OpenAI

- Crie uma API Key da OpenAI.
- Você vai precisar de um modelo de embeddings e de um modelo de LLM para responder. Consulte a documentação oficial da OpenAI para ver os modelos disponíveis.

## Gemini

- Crie uma API Key da Google.
- Você vai precisar de um modelo de embeddings e de um modelo de LLM para responder. Consulte a documentação oficial do Google para ver os modelos disponíveis.

Os limites de requisições gratuitas dos modelos podem mudar com frequência. Para informações atualizadas, consulte a documentação oficial do Google.

## Escolha dos modelos

Este desafio não fixa modelos. Nomes e versões mudam com frequência e alguns são descontinuados, então faz parte do desafio consultar a documentação oficial do provedor que você escolher, ver quais modelos estão disponíveis no momento e selecionar os que atendem ao objetivo. Para o volume deste desafio, os modelos mais leves e baratos de cada provedor são suficientes.

Atenção: modelos de embedding diferentes geram vetores com dimensões diferentes. A tabela de vetores é criada na primeira ingestão, já com a dimensão do modelo que você escolheu. Se você trocar de modelo de embeddings depois disso, a ingestão passa a falhar por incompatibilidade de dimensão. Nesse caso é responsabilidade sua apagar a collection existente (ou o volume do banco) e refazer a ingestão do zero com o novo modelo.

## Requisitos

### 1. Ingestão do PDF

- O PDF deve ser dividido em chunks de 1000 caracteres com overlap de 150.
- Cada chunk deve ser convertido em embedding.
- Os vetores devem ser armazenados no banco de dados PostgreSQL com pgVector.

### 2. Consulta via CLI

Criar um script Python para simular um chat no terminal.

Passos ao receber uma pergunta:

- Vetorizar a pergunta.
- Buscar os 10 resultados mais relevantes (k=10) no banco vetorial.
- Montar o prompt e chamar a LLM.
- Retornar a resposta ao usuário.

Prompt a ser utilizado:

```
CONTEXTO:
{resultados concatenados do banco de dados}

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
{pergunta do usuário}

RESPONDA A "PERGUNTA DO USUÁRIO"
```

## Estrutura obrigatória do projeto

Faça um fork do repositório para utilizar a estrutura abaixo: https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca

```
├── docker-compose.yml
├── requirements.txt      # Dependências
├── .env.example          # Template das variáveis de ambiente
├── src/
│   ├── ingest.py         # Script de ingestão do PDF
│   ├── search.py         # Script de busca
│   ├── chat.py           # CLI para interação com usuário
├── document.pdf          # PDF para ingestão
└── README.md             # Instruções de execução
```

## VirtualEnv para Python

Crie e ative um ambiente virtual antes de instalar dependências:

```
python3 -m venv venv
source venv/bin/activate
```

## Ordem de execução

1. Subir o banco de dados:

```
docker compose up -d
```

2. Executar ingestão do PDF:

```
python src/ingest.py
```

3. Rodar o chat:

```
python src/chat.py
```

## Entregável

Repositório público no GitHub contendo todo o código-fonte e README com instruções claras de execução do projeto.