# `stock-count` — Contagens de estoque

> **Estado:** implementado no backend e no frontend, com a baixa pela contagem e pela etiqueta e o CMV por ciclo de fechamento ([ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md)). O que ficou pendente está no [SUMMARY](./SUMMARY.md).

## 1. O problema

O saldo do RistoApp vem do livro-razão e pode não coincidir com o que existe na prateleira. Antes, o restaurante conferia o estoque em planilhas paralelas, sem histórico, sem responsável e sem valor da diferença.

## 2. A visão

O administrador planeja **rotinas** de contagem (diária, semanal, quinzenal, mensal) sobre **grupos** de insumos, ou abre uma **contagem avulsa**. O estoquista mede o que existe, em uma ou várias parcelas, e envia. O administrador confere a divergência, pede recontagem do que duvidar e **valida**. A validação dá baixa no estoque: o bruto pela contagem e o semi-preparado pela etiqueta.

## 3. Como funciona (resumo)

1. **Planejar:** grupos opcionais e rotinas com agenda calculada na leitura. Nenhuma ocorrência é gravada antes de alguém iniciar.
2. **Executar:** a composição é congelada ao iniciar. A contagem é cega para o estoquista: o servidor não mostra saldo nem diferença enquanto se mede.
3. **Conferir e validar:** divergência por item, pendências (etiqueta não lida, descarte, pote irregular) e aviso de movimento durante a contagem. A validação grava a baixa.
4. **Fechar o ciclo:** uma contagem completa de todos os insumos ativos fecha o ciclo. O CMV sai só de ciclos fechados.
5. **Estornar:** o admin desfaz uma contagem validada, com senha, e o estorno desfaz a baixa.

Detalhe e exemplos: [COMO-FUNCIONA](./COMO-FUNCIONA.md).

## 4. Decisões

| Documento | Conteúdo | Situação |
|-----------|----------|----------|
| [ACORDO](./ACORDO.md) | Decisões 1 a 33: base do módulo, contagem, medição e telas | Fechado; implementado |
| [ACORDO-CONTAGEM-E-ETIQUETA](./ACORDO-CONTAGEM-E-ETIQUETA.md) | Decisões 81 a 178: baixa pela contagem e pela etiqueta, CMV por ciclo, revisões 1 a 10 | Fechado; implementado |
| [ADR-002](./adr/ADR-002-BRUTO-PELA-CONTAGEM-SEMI-PELA-ETIQUETA.md) | Bruto baixado pela contagem, semi-preparado pela etiqueta | Aceita; revista em parte pela ADR-003 |
| [ADR-003](./adr/ADR-003-CICLOS-DE-FECHAMENTO-E-CMV.md) | Ciclo de fechamento comum e CMV por ciclo, sem estimativa | Aceita; implementada |
| [ACORDO-REMODELAGEM-CONTAGEM](./ACORDO-REMODELAGEM-CONTAGEM.md) | Decisões 184 a 203: rotinas arquivadas, nome da contagem, cartão por grupo, cozinheiro e finalização pelo admin | Em discussão; dúvidas D1 a D8 com o usuário |
| [ACORDO-VENDAS-E-CMV](../sales/ACORDO-VENDAS-E-CMV.md) (pasta `sales`) | Decisões 205 a 228: dia de vendas do fechamento, CMV % e volta das vendas ao relatório | Fechado; não implementado |
| [ACORDO-REMODELAGEM-VENDAS](../sales/ACORDO-REMODELAGEM-VENDAS.md) (pasta `sales`) | Decisões 239 e 258: motivo "faturamento a confirmar" e nome da cobertura | Em discussão; não implementado |
| [ADR-004](./adr/ADR-004-REMODELAGEM-CONTAGEM.md) | Arquitetura da remodelagem: arquivo de rotina, grupos de contagem fora de uso, responsável por cartão e papel cozinheiro | Proposta; aguarda aprovação |

As decisões têm numeração própria e são citadas pelas specs. Os números são estáveis: uma decisão substituída fica no texto com a marca da revisão.

## 5. Arquitetura (resumo)

- **Backend:** `backend/src/modules/stock_count/` (rotas, schemas, services e banco). A API fica em `/api/v1/stock-count`.
- **Frontend:** `frontend/src/features/stock-count/`.
- **Dependências:** `auth` e `inventory`, só pelos `public.py` deles. Nenhum módulo importa o `stock-count`.
- **Livro-razão:** a validação e o estorno gravam no `inventory`, pelo contrato público dele.

## 6. Documentos do módulo

| Arquivo | Para quê |
|---------|----------|
| [SUMMARY](./SUMMARY.md) | Estado atual: o que está pronto, onde está o código e o que ficou pendente |
| [CHANGELOG](./CHANGELOG.md) | Histórico de alterações, mais recente primeiro |
| [COMO-FUNCIONA](./COMO-FUNCIONA.md) | Documento único de funcionamento, com as regras, a rotina e o CMV por ciclo |
| [ACORDO](./ACORDO.md) e [ACORDO-CONTAGEM-E-ETIQUETA](./ACORDO-CONTAGEM-E-ETIQUETA.md) | Decisões do módulo |
| [adr/](./adr/) | ADR-002 e ADR-003 |
| [learn/](./learn/README.md) | Aprendizados do módulo |
| [figma/LINKS-CONTAGEM-E-ETIQUETA.md](./figma/LINKS-CONTAGEM-E-ETIQUETA.md) | Frames vigentes no Figma |

Specs, ordem e situação de cada uma: [`specs/stock-count/`](../../specs/stock-count/README.md).
