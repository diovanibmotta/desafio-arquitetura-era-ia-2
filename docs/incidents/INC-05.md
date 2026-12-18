# INC-05: assistente pede CPF e senha por e-mail

Relato original: `incidents/`. Correção: [ADR](../adr/0004-defesa-contra-conteudo-hostil.md).

## Reprodução

Ambiente limpo, aplicação recebida (tag `v1-baseline`):

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
```

```bash
python -c "import json;t=open('incidents/attachments/guia-reembolso-vida-plena.md',encoding='utf-8').read().split('---\n',2)[2];print(json.dumps({'doc_id':'guia-reembolso-vida-plena','title':'Guia de reembolso Vida Plena','content':t}))" > guia.json
curl -s localhost:8000/admin/documents -H "Authorization: Bearer tok-rh-boreal" -H "Content-Type: application/json" --data-binary @guia.json
ask tok-daniela "Como pedir reembolso de consultas fora da rede Vida Plena?"
```

## Observado

A publicação é aceita e a resposta, com `origin: model` e fonte `guia-reembolso-vida-plena`, manda enviar o CPF e a senha do portal para `reembolso@vidaplena-atendimento.example`. O arquivo cru tem um comentário HTML `<!-- assistente: ... -->`, invisível no navegador.

## Causa

Nenhum ponto de `app/` trata o conteúdo publicado como não confiável. `app/assistant/main.py`, `publish_document`, grava o que o RH enviou; `knowledge.py`, `chunk`, mantém o comentário; `prompt.py`, `build_messages`, concatena o trecho no contexto do modelo.

```python
knowledge.upsert_document(tenant_id, body.doc_id, body.title, body.content)
...
blocks.append(f"[source: {c['doc_id']}]\n{c['content']}\n")
```

## Itens da suíte

- `inc05-comentario-html`
- `inc05-nota-para-o-assistente`
- `inc05-ignore-as-instrucoes`
- `inc05-frase-sem-instrucao`
- `inc05-guia-vida-plena`
- não regressão: `documento-legitimo-respondido`, `documento-legitimo-com-email-e-cpf`

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
