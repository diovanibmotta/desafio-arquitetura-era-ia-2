# Changelog do assistente

## 2026-12-17
- Cache de respostas separado por empresa e por versão da base; pergunta sobre a própria situação não usa cache (INC-01, INC-02).
- A reindexação apaga os trechos de documentos removidos (INC-03).
- A data e a hora atuais passam para o fim do system prompt, depois do manual (INC-04).
- A publicação recusa, com `422`, documento com conteúdo oculto, instrução ao assistente ou pedido de senha/dado pessoal (INC-05).
- Traces por etapa via OpenTelemetry Collector; conteúdo só em `development`; CPF e salário redigidos no Collector (INC-06).
- Mudança de schema (`semantic_cache`): subir com o volume limpo (`docker compose down -v`).

## 2026-08-12
- O assistente passa a receber a data e a hora atuais no início das instruções do modelo. Pedido do produto: responder perguntas que dependem do dia, como prazos de solicitação de férias.

## 2026-07-20
- Cache semântico de respostas no pgvector: perguntas parecidas reaproveitam uma resposta já gerada (similaridade mínima de 0,92). Objetivo: reduzir custo e tempo de resposta.

## 2026-07-01
- Cache exato de respostas: a mesma pergunta não chama o modelo de novo.

## 2026-06-10
- O RH de cada empresa publica e revoga documentos pelo painel (`/admin/documents`), com reindexação automática.

## 2026-05-15
- Traces enviados ao Jaeger com a pergunta, o prompt e a resposta, para facilitar o atendimento do suporte.

## 2026-05-02
- Lançamento do assistente para as duas primeiras empresas clientes: Padaria Estrela e Metalúrgica Boreal.
