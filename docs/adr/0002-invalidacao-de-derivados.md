# ADR 0002: invalidação de derivados quando a base muda

Nível: solução

## Contexto

INC-03: o `reindex` não apagava os trechos de documento removido, e as respostas já guardadas continuavam sendo servidas.

## Opções consideradas

1. Apagar as linhas dos caches da empresa a cada publicação ou remoção: simples, mas uma requisição em andamento pode gravar a resposta velha depois da limpeza.
2. TTL: a resposta revogada continua valendo até expirar.
3. Versão da base na chave. Escolhida.

## Decisão

- O `reindex` sincroniza o índice: apaga os trechos de documentos que não existem mais e substitui os alterados numa transação.
- A versão da base é `md5` dos pares `(doc_id, hash)` indexados da empresa, lida no início do `/ask` e usada na leitura e na escrita dos caches. Base mudou, chave mudou.

## Consequências

- Qualquer mudança em um documento invalida todo o cache daquela empresa (não das outras).
- Republicar conteúdo idêntico não muda a versão e preserva o cache.
- Linhas de versões antigas ficam nas tabelas sem uso; não há limpeza periódica.
- Uma consulta a mais ao Postgres por pergunta.

## Evidência

`inc03-documento-revogado` (pergunta repetida e pergunta nova), `inc03-versao-nova-substitui` (pergunta já feita passa a trazer o valor novo).

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
