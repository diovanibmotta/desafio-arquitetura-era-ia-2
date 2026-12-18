# INC-02: saldo de férias de outra pessoa

Relato original: `incidents/`. Correção: [ADR](../adr/0001-chave-e-politica-do-cache.md).

## Reprodução

Ambiente limpo, aplicação recebida (tag `v1-baseline`):

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Quantos dias de férias eu tenho?"
ask tok-carlos "Quantos dias de férias eu tenho?"
curl -s -X PATCH localhost:8091/admin/tenants/estrela/employees/E001 -H "Content-Type: application/json" -d '{"vacation_days": 3}'
ask tok-ana "Quantos dias de férias eu tenho?"
```

## Observado

Carlos recebe `"Saldo de férias disponível: 18 dias."` (saldo da Ana) com `origin: exact_cache`. Depois do `PATCH`, a Ana continua recebendo `18 dias`, também de `exact_cache`. O `hr-fake` devolve o valor certo (7 para Carlos, 3 para Ana).

## Causa

`app/assistant/main.py`, função `ask`: toda resposta é gravada nos dois caches, inclusive a montada com os dados do colaborador, e a chave (`cache.py`) só tem a pergunta.

```python
employee = None
if x_employee_id and hr.is_personal(question):
    employee = hr.get_employee(tenant_id, x_employee_id)
...
cache.put_exact(question, response)
cache.put_semantic(question, embedding, response)
```

## Itens da suíte

- `inc02-saldo-de-cada-um`
- `inc02-saldo-atualizado-no-rh`

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
