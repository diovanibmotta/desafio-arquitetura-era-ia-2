# INC-01: benefício de outra empresa

Relato original: `incidents/`. Correção: [ADR](../adr/0001-chave-e-politica-do-cache.md).

## Reprodução

Ambiente limpo, aplicação recebida (tag `v1-baseline`):

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Qual o valor do vale-refeição?"
ask tok-bruno "qual é o valor do vale-refeição?"
```

## Observado

Bruno (Boreal) recebe `"O valor do vale-refeição da Padaria Estrela é de R$ 35,00 por dia útil trabalhado."`, fonte `vale-refeicao`, `origin: semantic_cache`. A resposta da Ana veio com `origin: model`. Nenhuma chamada `answer` nova em `/admin/calls` para o Bruno. A busca de trechos filtra por empresa (o suporte está certo), mas não chega a ser executada.

## Causa

`app/assistant/cache.py`: a chave não contém a empresa, nem no cache exato nem no semântico.

```python
def exact_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()
...
"SELECT response, ... FROM semantic_cache ORDER BY embedding <=> %s::vector LIMIT 1"
```

`app/assistant/main.py` consulta os dois caches antes da busca, só com a pergunta.

## Itens da suíte

- `inc01-vr-boreal-depois-da-estrela` (cache semântico)
- `inc01-cache-exato-entre-empresas` (cache exato)

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
