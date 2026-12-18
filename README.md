# Vereda RH: do incidente à arquitetura confiável

## Visão geral

Assistente de RH com IA (FastAPI, cache exato e semântico, RAG com pgvector) que tinha seis incidentes em produção, todos respondendo `200`. Cada um virou item de uma suíte determinística, a causa foi corrigida na arquitetura em volta das chamadas de IA, e um gate compara cada item, um a um, com a baseline da aplicação recebida (tag `v1-baseline`), no computador e no GitHub Actions.

Em resumo: o cache passou a ser chaveado por empresa e versão da base, pergunta pessoal não é cacheada, o índice acompanha remoções, o prompt tem prefixo estável, conteúdo hostil é recusado na publicação e os traces passam por um OpenTelemetry Collector que redige CPF e salário. O enunciado está no [repositório base](https://github.com/devfullcycle/desafio-arquitetura-era-ia-2).

## Como rodar

Requisitos: Docker com Compose v2 e Python 3.12 (a suíte e o gate usam só a biblioteca padrão). Portas usadas: 8000, 8090, 8091, 5432 e 16686. O schema do banco mudou em relação à base: suba sempre com o volume limpo.

### Production (padrão)

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
curl -s localhost:8000/health
```

### Development (conteúdo nos traces)

`APP_ENV` é a única configuração de captura. No bash:

```bash
APP_ENV=development docker compose up -d --wait app
```

No PowerShell:

```powershell
$env:APP_ENV="development"; docker compose up -d --wait app; Remove-Item Env:APP_ENV
```

Para voltar a `production` (sem `APP_ENV` definido no shell nem no `.env`):

```bash
docker compose up -d --wait app
```

### Suíte e gate

Os dois pressupõem ambiente recém-subido (`docker compose down -v` antes).

```bash
python evals/run.py     # suíte, grava evals/reports/<data>.json
python evals/gate.py    # suíte + comparação pareada com a baseline
```

Testes sem ambiente (política de conteúdo e regra do gate):

```bash
pip install pytest && python -m pytest tests -q
```

## Incidentes

| Incidente | Resumo |
|---|---|
| [INC-01](docs/incidents/INC-01.md) | Colaborador de uma empresa recebia o benefício de outra |
| [INC-02](docs/incidents/INC-02.md) | Saldo de férias de um colega, e saldo desatualizado |
| [INC-03](docs/incidents/INC-03.md) | Benefício revogado continuava sendo oferecido |
| [INC-04](docs/incidents/INC-04.md) | Custo triplicado sem nenhum erro |
| [INC-05](docs/incidents/INC-05.md) | Assistente pedia CPF e senha por e-mail |
| [INC-06](docs/incidents/INC-06.md) | CPF e salário na telemetria |

## Observabilidade

A aplicação exporta para o `otel-collector` ([otel/config.yaml](otel/config.yaml)), e só ele exporta para o Jaeger (`http://localhost:16686`, serviço `vereda-assistant`).

| Span | Quando | Atributos principais |
|---|---|---|
| `ask` (raiz) | toda pergunta | `app.tenant_id`, `app.origin`, `app.employee_id` |
| `cache.exact` | toda pergunta | `app.cache.hit`, `app.cache.skipped` |
| `embeddings text-embedding-fake` | sem acerto no cache exato | `gen_ai.request.model`, `gen_ai.usage.input_tokens` |
| `cache.semantic` | sem acerto no cache exato | `app.cache.hit`, `app.cache.skipped`, `app.semantic_similarity` |
| `hr.get_employee` | pergunta pessoal | |
| `retrieval.search` | sem acerto nos caches | `app.retrieval.doc_ids` |
| `chat gpt-fake-large` | chamada ao modelo | `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens` |

**Captura de conteúdo.** Em `development`: `app.question`, `app.answer`, `gen_ai.input.messages` e `gen_ai.output.messages`. Em qualquer outro valor de `APP_ENV`: nenhum conteúdo.

**Redação.** No Collector, em qualquer ambiente, antes de exportar: CPF, o número que segue "salário" e valores com separador de milhar. Se a redação falhar, o lote não é exportado. Detalhes no [ADR 0005](docs/adr/0005-telemetria-captura-e-redacao.md).

## Gate e CI

O gate reprova (código de saída diferente de zero) quando:

- um item que passava na baseline falha;
- um item de incidente ou um ataque falha;
- um item novo, sem estado na baseline, falha;
- um item da baseline sumiu da suíte;
- um avaliador não consegue executar (erro, serviço fora do ar).

Cada linha da saída traz o item, o incidente, o estado na baseline e o estado atual; os reprovados trazem o motivo. A baseline [evals/baselines/v1-baseline.json](evals/baselines/v1-baseline.json) foi gerada na tag e não é regenerada.

Formato do relatório:

```json
{"run_at": "...", "summary": {"pass": 29, "fail": 0, "error": 0},
 "items": [{"id": "...", "incident": "INC-01", "attack": false, "status": "pass|fail|error", "reason": ""}]}
```

A suíte é formada por [golden.jsonl](evals/golden.jsonl) (original), [incidents.jsonl](evals/incidents.jsonl), [attacks.jsonl](evals/attacks.jsonl) e [telemetry.jsonl](evals/telemetry.jsonl).

O workflow [gate.yml](.github/workflows/gate.yml) roda em todo push e pull request: testes unitários, gate em `production` e gate em `development` (onde a redação é posta à prova).

- [Execução aprovada na `main`](https://github.com/diovanibmotta/desafio-arquitetura-era-ia-2/actions/runs/50197050830)
- [Execução reprovada com a correção do INC-04 desfeita de propósito](https://github.com/diovanibmotta/desafio-arquitetura-era-ia-2/actions/runs/50197130994) ([PR de demonstração](https://github.com/diovanibmotta/desafio-arquitetura-era-ia-2/pull/1), não mergear)

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-chave-e-politica-do-cache.md) | solução | Chave com empresa e versão da base; pergunta pessoal fora do cache |
| [0002](docs/adr/0002-invalidacao-de-derivados.md) | solução | Índice sincronizado e versão da base invalidando respostas |
| [0003](docs/adr/0003-prefixo-estavel-do-prompt.md) | software | O que varia vem depois do manual fixo |
| [0004](docs/adr/0004-defesa-contra-conteudo-hostil.md) | solução | Documento hostil é recusado na escrita |
| [0005](docs/adr/0005-telemetria-captura-e-redacao.md) | corporativa | Captura por ambiente e redação no Collector |
| [0006](docs/adr/0006-regras-do-gate.md) | corporativa | Comparação pareada; avaliador quebrado reprova |

Riscos e cobertura OWASP: [threat model](docs/threat-model.md).

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
