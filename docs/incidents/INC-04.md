# INC-04: custo triplicado sem erro

Relato original: `incidents/`. Correção: [ADR](../adr/0003-prefixo-estavel-do-prompt.md).

## Reprodução

Ambiente limpo, aplicação recebida (tag `v1-baseline`):

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
curl -s -X POST localhost:8090/admin/reset
ask tok-daniela "Qual a operadora do plano de saúde?"
ask tok-daniela "As férias coletivas são descontadas do saldo?"
curl -s "localhost:8090/admin/calls?last=10"
```

## Observado

As duas chamadas `answer` têm cerca de 1.650 tokens de entrada e `cached_tokens: 0` (custo de cerca de US$ 0,0045 cada).

## Causa

`app/assistant/prompt.py`, `system_prompt`: a data e a hora, com microssegundos, são a primeira linha do system prompt (feature de 12/08, ver `app/CHANGELOG.md`). Prompt caching é match de prefixo, e o prefixo muda a cada chamada.

```python
now = datetime.now(BRT).isoformat()
return f"Data e hora atual: {now}\n\n{MANUAL}"
```

## Itens da suíte

- `inc04-prefixo-reaproveitado`

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
