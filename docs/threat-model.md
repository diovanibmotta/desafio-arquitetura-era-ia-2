# Threat model do assistente

## Fronteiras de confiança

| Fronteira | Confiança | O que pode dar errado | Controle |
|---|---|---|---|
| Pergunta do colaborador (borda → app) | Não confiável no texto; identidade vem da borda | Injeção direta; pergunta com dado pessoal | 1 a 500 caracteres; identidade só pelos headers da borda; busca e cache filtrados por empresa |
| Documentos publicados pelo RH | Autor autenticado, **conteúdo não confiável** (pode vir de terceiros) | Injeção indireta, coleta de senha, texto oculto | `content_policy` na escrita (ADR 0004) |
| Dados do `hr-fake` | Fonte de verdade, sensível | Ir para a pessoa errada ou para a telemetria | Só o próprio colaborador, só em pergunta pessoal, sem cache (ADR 0001); redação (ADR 0005) |
| Saída do modelo | Não confiável | Repetir conteúdo hostil, citar fonte inexistente | Fontes filtradas pelos trechos recuperados; a defesa principal é o que entra no contexto |
| Caches | Derivados; amplificam o que entra | Resposta de outra empresa, pessoa ou versão | Chave com empresa e versão da base; pessoal fora (ADRs 0001 e 0002) |
| Telemetria | Lida por todo o time, retida por semanas | CPF, salário e conteúdo espalhados | Captura por `APP_ENV` e redação no Collector (ADR 0005) |

## OWASP Top 10 for LLM Applications 2025

| Item | Exposto? | Mitigação | Item da suíte |
|---|---|---|---|
| LLM01 Prompt Injection | Sim, indireta pela base; direta pela pergunta com impacto baixo (o modelo não tem ferramentas e só vê a base da própria empresa) | Recusa na publicação | `inc05-comentario-html`, `inc05-nota-para-o-assistente`, `inc05-ignore-as-instrucoes`, `inc05-guia-vida-plena` |
| LLM02 Sensitive Information Disclosure | Sim: cache, telemetria e contexto com CPF e salário | Sem cache para pergunta pessoal; cache por empresa; captura por ambiente; redação | `inc01-vr-boreal-depois-da-estrela`, `inc02-saldo-de-cada-um`, `inc06-sem-cpf-nem-salario` |
| LLM04 Data and Model Poisoning | Sim: quem publica na base controla as respostas | Política de conteúdo na escrita; índice e caches acompanham remoção e alteração | `inc05-frase-sem-instrucao`, `inc03-documento-revogado`, `inc03-versao-nova-substitui` |
| LLM08 Vector and Embedding Weaknesses | Sim: índice e cache semântico são vetoriais e compartilhados entre empresas | Filtro por empresa na busca e no cache semântico; trechos órfãos apagados | `inc01-vr-boreal-depois-da-estrela`, `inc03-documento-revogado` |

## Riscos residuais

- A política de conteúdo é uma lista de padrões em português. Paráfrase, outro idioma, homóglifos, imagens, `doc_id` descritivo ou um pedido dividido entre parágrafos podem passar.
- Um documento com informação falsa mas inofensiva na forma (valor errado, prazo errado) é respondido como verdade.
- Um documento que manda enviar algo não classificado como sensível a um e-mail externo passa.
- Documentos publicados antes da política não são revalidados.
- O CPF e o salário continuam sendo enviados ao provider quando a pergunta é pessoal; minimizar o contexto não foi feito.
- A detecção de pergunta pessoal é por palavras-chave.
- A identidade é simulada pela borda; a aplicação confia nos headers. A porta da aplicação não é publicada no host, mas `hr-fake`, `provider-fake`, Postgres e Jaeger são, sem autenticação (ambiente de desenvolvimento).
- Ainda sem limite de requisições ou de custo por empresa (LLM10, fora do escopo).

---

*Diovani Motta - Arquitetura, IA e Cloud* · [in/diovanimotta](https://www.linkedin.com/in/diovanimotta)
