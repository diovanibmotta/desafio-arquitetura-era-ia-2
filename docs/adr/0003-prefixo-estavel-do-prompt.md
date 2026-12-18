# ADR 0003: prefixo estável do prompt

Nível: software

## Contexto

INC-04: a feature de 12/08 colocou data e hora na primeira linha do system prompt. O cache do provider é por prefixo, e o prefixo passou a mudar a cada chamada.

## Opções consideradas

1. Remover a data: quebra a feature. Descartada.
2. Arredondar para o dia: ainda invalida diariamente e muda o que o produto pediu.
3. Mover data e hora para depois do manual. Escolhida.
4. Mover para a mensagem do usuário: efeito equivalente; mantida no system para continuar sendo instrução, não pergunta.

## Decisão

`system prompt = manual fixo (~1.400 tokens) + data e hora atuais`. Regra: tudo o que varia vem depois de tudo o que é fixo.

## Consequências

- Qualquer texto variável acrescentado antes ou dentro do manual reabre o incidente; o item da suíte pega.
- Se o manual cair abaixo de 1.024 tokens, o provider deixa de cachear.

## Evidência

`inc04-prefixo-reaproveitado`: a segunda chamada `answer` tem `cached_tokens >= 1024`. A data no contexto é conferida no trace em `development` (`inc06-conteudo-conforme-ambiente`).

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
