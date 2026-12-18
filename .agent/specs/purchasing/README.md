# Specs de Compras — RistoApp

Módulo `purchasing` (menu "Compras"). **Acordo fechado em 2026-12-18**, 21 decisões numeradas em [`ACORDO.md`](../../docs/purchasing/ACORDO.md) (skill `series`, fase 1). Próxima fase: specs de backend da **Onda 1** (fase 2). Ainda não há spec escrita nem roteiro; o roteiro só nasce depois do design.

## Onde ler (nesta ordem)

1. [`docs/purchasing/ACORDO.md`](../../docs/purchasing/ACORDO.md): decisões 1–21, consequências, esboço de endpoints, mapa de ondas (§5) e pendências (§6).
2. [`docs/purchasing/VISAO-FUNCIONALIDADES-V2.md`](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md): lista objetiva por código (F-, I-, P-, R-, E-, V-, A-); cada spec cita os códigos que cobre.
3. `docs/purchasing/anexos/` e a V1: só sob demanda, para tirar dúvida do texto original.

## Onda 1: base de fornecedores no `inventory`

Quase toda a onda mora no `inventory` (decisão 7, opção C: fornecedor, vendedores, vínculo insumo × fornecedor e preço no `inventory`, com tabelas e arquivos próprios para extração futura). O backend do `purchasing` só começa na Onda 2. Os arquivos das specs ficam em `.agent/specs/inventory/` (próximos números: Inventory 52 em diante); este índice mantém o mapa da série.

| Spec (proposta) | Escopo | Cobre | Decisões |
|-----------------|--------|-------|----------|
| Fornecedores e vendedores | Tabelas `suppliers` e `supplier_vendors`, CRUD, status Ativo/Inativo, vendedor principal, telefone BR, lista com contadores | F-01, F-02, F-05 | 7, 8 |
| Vínculo, preço e histórico | `supplier_items` e `supplier_price_history`, preço na unidade-base, edição manual, endpoint de detalhe do insumo com fornecedores | F-03, F-04, I-01, I-02, I-05 | 7, 9 |
| Fornecedor na Entrada | Fornecedor no corpo da Entrada, validação do vínculo, atualização de preço na mesma transação, origem `purchasing` e as duas funções públicas em `public.py` (gravar Entrada; estornar linha de origem `purchasing`), teste de arquitetura | I-03, I-04; base técnica de E-01 e E-03 | 5, 7, 9 |

A divisão em três é uma proposta; a sessão de specs pode reagrupar se o checklist da skill `spec` §4 pedir, registrando o motivo.

## Ondas seguintes (fora desta fase)

- **Onda 2 (pedido):** `stock_count` expõe leitura pública de consumo por ciclo validado; `purchasing` backend de pedido, rascunho, insumos importantes, recebimento e estorno.
- **Onda 3 (gestão):** recorrência, Visão Geral e Análise de preços.
- **Design:** uma sessão depois das specs de backend (skill `series`, fase 3).

## Pendências que as specs da Onda 1 devem resolver ou registrar

- Constraint `(company_id, id)` em `inventory_items` (chave composta para isolamento de tenant no vínculo): decidir na spec do vínculo.
- Como obter consumo por ciclo no `stock_count` (parcial, estornado): conferir na spec da Onda 2; não bloqueia a Onda 1.
- Nomes finais de menu e termos na tela: ficam para o design.
