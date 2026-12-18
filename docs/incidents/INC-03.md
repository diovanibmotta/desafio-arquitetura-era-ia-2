# INC-03: benefício revogado continua sendo oferecido

Relato original: `incidents/`. Correção: [ADR](../adr/0002-invalidacao-de-derivados.md).

## Reprodução

Ambiente limpo, aplicação recebida (tag `v1-baseline`):

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Qual o valor do auxílio academia?"
curl -s -X DELETE localhost:8000/admin/documents/auxilio-academia -H "Authorization: Bearer tok-rh-estrela"
ask tok-carlos "Qual o valor do auxílio academia?"
ask tok-ana "Como funciona o auxílio academia da empresa?"
docker compose exec -T postgres psql -U vereda -d vereda -c "select doc_id, count(*) from chunks where tenant_id='estrela' and doc_id='auxilio-academia' group by 1"
```

## Observado

A remoção responde `200` e o `reindex` não menciona o documento removido. A pergunta já feita devolve `R$ 80,00` de `exact_cache`. A pergunta nova devolve `R$ 80,00` com `origin: model`, citando `auxilio-academia`. O banco ainda tem 2 chunks do documento.

## Causa

Duas causas. `app/assistant/knowledge.py`, `reindex`: percorre só os documentos que existem; os chunks de um documento removido nunca são apagados.

```python
for doc_id, title, content, doc_hash in documents:
    if indexed.get(doc_id) == doc_hash:
        ...
```

`app/assistant/cache.py`: nada invalida as respostas derivadas da base quando ela muda.

## Itens da suíte

- `inc03-documento-revogado`
- `inc03-versao-nova-substitui`

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
