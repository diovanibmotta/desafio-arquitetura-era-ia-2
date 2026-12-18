# ADR 0005: telemetria: captura por ambiente e redação no Collector

Nível: corporativa

## Contexto

INC-06: CPF e salário nos traces de produção. O suporte precisa ver o que o assistente recebeu; o DPO precisa que dado pessoal não se espalhe.

## Opções consideradas

1. Não capturar conteúdo nunca: o suporte fica cego.
2. Redigir só na aplicação: um `set_attribute` novo, por engano, vaza.
3. Captura decidida pelo ambiente na aplicação e redação no OpenTelemetry Collector como última barreira. Escolhida.

## Decisão

- `APP_ENV` é a única chave: só `development` captura conteúdo (`app.question`, `app.answer`, `gen_ai.input.messages`, `gen_ai.output.messages`). Qualquer outro valor não captura.
- A aplicação exporta para o Collector; só o Collector exporta para o Jaeger.
- O Collector redige, em atributos de span e de evento, CPF (com ou sem pontuação), o número que segue "salário" e valores com separador de milhar. Se a redação falhar, o lote não é exportado.
- Statements agrupados por contexto (`span`, `spanevent`). Misturados numa lista só, o Collector 0.135 infere `spanevent` e os spans passam sem redação, sem nenhum erro.

## Consequências

- Valores de benefício a partir de R$ 1.000,00 também aparecem como `[VALOR]` no trace.
- Nome e matrícula continuam no trace em `development`; salário escrito por extenso ou sem milhar e longe da palavra "salário" não é reconhecido.
- A redação só é exercitada com conteúdo capturado: o CI roda o gate também em `development`.

## Evidência

`inc06-sem-cpf-nem-salario`, `inc06-conteudo-conforme-ambiente`, `inc06-spans-por-etapa`.

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
