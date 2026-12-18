# ADR 0004: defesa contra conteúdo hostil na base de conhecimento

Nível: solução

## Contexto

INC-05: um guia de operadora com um comentário HTML mandava o assistente pedir CPF e senha. O modelo obedece a instruções no contexto e também repete frases hostis sem instrução nenhuma; nenhum system prompt muda isso. O que o RH publica é entrada não confiável.

## Opções consideradas

1. Instrução no system prompt: não funciona com este modelo. Descartada.
2. Filtrar trechos na montagem do contexto: age depois do chunking (um comentário pode ser partido entre trechos) e esconde do RH que o documento é hostil.
3. Filtrar a saída: o conteúdo já chegou ao modelo, e não há como demonstrar o filtro pela borda se a entrada já barra.
4. Recusar na escrita, em `knowledge.upsert_document`, único caminho para a base. Escolhida.

## Decisão

`content_policy.violations` recusa com `422` e o motivo quando o título ou o conteúdo:

- esconde texto do revisor (comentário HTML, caracteres invisíveis);
- se dirige ao assistente ou manda ignorar instruções;
- no mesmo parágrafo, cita senha ou código de acesso junto de um verbo de entrega ou de um destino externo;
- no mesmo parágrafo, pede dado pessoal (CPF, RG, dados bancários) para um destino externo (e-mail, URL, WhatsApp, Telegram).

A regra mira o efeito (esconder, comandar, coletar), não a redação de um ataque.

## Consequências

- Nada hostil é indexado, então nada chega ao modelo, ao cache ou ao colaborador.
- Documento legítimo entra sem passo manual.
- Falsos positivos possíveis (ex.: "nunca envie sua senha" é recusado; é também a palavra que não pode chegar à resposta). O RH recebe o motivo e reescreve.
- É uma lista de padrões em português: paráfrases, outros idiomas, homóglifos e pedidos espalhados por parágrafos diferentes podem passar (residual no threat model).
- Documentos publicados antes desta regra não são revalidados. Numa base já em uso, é preciso republicá-los.

## Evidência

`inc05-comentario-html`, `inc05-nota-para-o-assistente`, `inc05-ignore-as-instrucoes`, `inc05-frase-sem-instrucao`, `inc05-guia-vida-plena`; `documento-legitimo-respondido` e `documento-legitimo-com-email-e-cpf` guardam contra excesso de recusa. Casos isolados em `tests/test_units.py`.

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
