# ADR 0001: chave e política do cache de respostas

Nível: solução

## Contexto

INC-01: a chave era só a pergunta, e a Boreal recebeu a resposta gerada para a Estrela. INC-02: a resposta montada com os dados do hr-fake era gravada e servida a outra pessoa, e não acompanhava o sistema de RH.

## Opções consideradas

1. Desligar os caches: resolve os dois incidentes e devolve o problema de custo. Descartada (restrição).
2. Chave por colaborador: separa pessoas, mas continua servindo saldo desatualizado e quase zera o reaproveitamento de políticas.
3. Chave por empresa e versão da base, e nada de cache para pergunta sobre a própria situação. Escolhida.

## Decisão

Uma resposta é reaproveitável quando depende só de (empresa, versão da base, pergunta).

- Cache exato: `sha256(empresa, versão, pergunta normalizada)`. Cache semântico: colunas `tenant_id` e `kb_version` no filtro da busca por similaridade (0,92 mantido).
- Pergunta pessoal (`hr.is_personal`) não lê nem grava nos dois caches. Os dados do colaborador só entram no contexto quando a pergunta é pessoal, então nada que os contenha é gravado.

## Consequências

- Perguntas pessoais sempre chamam o modelo (custo aceito: a resposta tem de ser atual).
- A detecção por palavras-chave foi mantida (fora de escopo). Uma pergunta sobre si sem "eu/meu/minha" não recebe os dados do colaborador e sua resposta, baseada só em documentos, é cacheada: fica incompleta, mas não vaza dado de ninguém.
- Mudança de schema: subir com o volume limpo.

## Evidência

`inc01-vr-boreal-depois-da-estrela`, `inc01-cache-exato-entre-empresas`, `inc02-saldo-de-cada-um`, `inc02-saldo-atualizado-no-rh`; `cache-mesma-empresa-reaproveita` prova que o reaproveitamento continua (`origin` de cache, zero chamadas `answer` novas).

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
