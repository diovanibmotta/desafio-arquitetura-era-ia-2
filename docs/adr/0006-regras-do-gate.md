# ADR 0006: regras do gate de qualidade

Nível: corporativa

## Contexto

Os seis incidentes responderam `200`. Média de acertos não diz o que piorou, e avaliador fora do ar não pode parecer sucesso.

## Opções consideradas

1. Limiar de média: um item crítico quebra enquanto a média sobe.
2. Exigir 100% sem baseline: não diz o que a versão recebida já fazia.
3. Comparação pareada, item a item, com a baseline da tag `v1-baseline`. Escolhida.

## Decisão

Reprova quando: um item que passava falha; um item de incidente ou ataque falha; um item novo (sem baseline) falha; um item da baseline sumiu; um avaliador não executa (`error`). Os avaliadores são código determinístico. A baseline não é regenerada na `main`.

## Consequências

- Todo incidente novo entra como item e passa a ser obrigatório.
- A suíte depende de ambiente recém-subido; rodar duas vezes seguidas sem `down -v` reprova itens que esperam `origin: model`.

## Evidência

`tests/test_units.py::test_regra_do_gate`; contra o `app/` da `v1-baseline` o gate reprova 14 itens de incidente (o de CPF e salário passa, porque a redação no Collector continua ativa); com o serviço `app` parado reprova por erro de avaliador.

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
