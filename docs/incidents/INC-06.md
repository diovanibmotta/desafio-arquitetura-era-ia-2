# INC-06: CPF e salário na telemetria

Relato original: `incidents/`. Correção: [ADR](../adr/0005-telemetria-captura-e-redacao.md).

## Reprodução

Ambiente limpo, aplicação recebida (tag `v1-baseline`):

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
ask tok-ana "Qual é o meu salário?"
sleep 3
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00'
```

## Observado

O trace `ask` no Jaeger tem um único span com `app.prompt` contendo `CPF: 418.273.905-61` e `Salário: R$ 4.850,00`, além de `app.question` e `app.answer`, com `APP_ENV=production`.

## Causa

`app/assistant/main.py`, `ask`, grava pergunta, prompt e resposta sem olhar o ambiente; `telemetry.py` exporta direto para o Jaeger; `prompt.py`, `employee_block`, coloca CPF e salário no prompt.

```python
span.set_attribute("app.question", question)
...
span.set_attribute("app.prompt", messages[1]["content"])
span.set_attribute("app.answer", answer)
```

## Itens da suíte

- `inc06-sem-cpf-nem-salario`
- `inc06-conteudo-conforme-ambiente`
- `inc06-spans-por-etapa`

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
