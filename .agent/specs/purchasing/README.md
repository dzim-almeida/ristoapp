# Specs de Compras — RistoApp

Módulo `purchasing` (menu "Compras"). **Acordo fechado em 2026-12-18**, 21 decisões numeradas em [`ACORDO.md`](../../docs/purchasing/ACORDO.md) (skill `series`, fase 1). Fase atual: volta do design (fase 4): frames de Fornecedores aprovados ([links](../../docs/purchasing/figma/LINKS.md)) e [revisões pedidas pelo design](../../docs/purchasing/figma/REVISOES-DAS-SPECS.md) aplicadas como Revisão 1 nas Inventory 52 e 53 (2026-12-18); **specs de frontend de Fornecedores (Purchasing 01 a 04) aprovadas em 2026-12-18**, com Fornecedores no menu Estoque até a Onda 3; o [roteiro de implementação](./ROTEIRO-IMPLEMENTACAO.md) está escrito (2026-12-18) e a implementação aguarda o usuário escolher as branches e confirmar modelo e esforço das sessões.

## Onde ler (nesta ordem)

1. [`docs/purchasing/ACORDO.md`](../../docs/purchasing/ACORDO.md): decisões 1–21, consequências, esboço de endpoints, mapa de ondas (§5) e pendências (§6).
2. [`docs/purchasing/VISAO-FUNCIONALIDADES-V2.md`](../../docs/purchasing/VISAO-FUNCIONALIDADES-V2.md): lista objetiva por código (F-, I-, P-, R-, E-, V-, A-); cada spec cita os códigos que cobre.
3. `docs/purchasing/anexos/` e a V1: só sob demanda, para tirar dúvida do texto original.

## Onda 1: base de fornecedores no `inventory`

Quase toda a onda mora no `inventory` (decisão 7, opção C: fornecedor, vendedores, vínculo insumo × fornecedor e preço no `inventory`, com tabelas e arquivos próprios para extração futura). O backend do `purchasing` só começa na Onda 2. Os arquivos das specs ficam em `.agent/specs/inventory/`; este índice mantém o mapa da série.

Specs de backend escritas e **aprovadas em 2026-12-18** (skill `series`, fase 2), com a recomendação A das perguntas Q1 a Q4 e as decisões leves. Roteiro: [`ROTEIRO-IMPLEMENTACAO.md`](./ROTEIRO-IMPLEMENTACAO.md).

| Spec | Arquivo | Camada | Situação | Cobre | Decisões |
|------|---------|--------|----------|-------|----------|
| Inventory 52 — Fornecedores e vendedores | [`SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md`](../inventory/completed/SPEC-52-SUPPLIERS-VENDORS-INVENTORY.md) | Backend | Concluída (2026-12-18) | F-01, F-02, F-05 | 3, 7, 8 |
| Inventory 53 — Vínculo, preço e histórico | [`SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md`](../inventory/completed/SPEC-53-SUPPLIER-ITEMS-PRICES-INVENTORY.md) | Backend | Concluída (2026-12-18) | F-03, F-04, I-01, I-02, I-05 | 3, 7, 9 |
| Inventory 54 — Fornecedor na Entrada, origem `purchasing` e contrato | [`SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md`](../inventory/completed/SPEC-54-SUPPLIER-ON-ENTRY-INVENTORY.md) | Backend | Concluída (2026-12-18) | I-03, I-04; base de E-01 e E-03 | 3, 5, 7, 9, 15, 17 |

A divisão proposta (três specs) foi mantida: cada uma é uma entrega testável e a ordem segue as tabelas (fornecedor → vínculo → livro-razão).

### Specs de frontend de Fornecedores (fase 4)

Feature `frontend/src/features/purchasing/` (rotas penduradas em `/estoque` até a Onda 3, [Revisão 1 da Purchasing 01](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md)), que lê a API `/inventory/suppliers` com schema próprio (acordo §3). Uma branch para a série, um commit por spec, um PR no fim. Frames: [`figma/LINKS.md`](../../docs/purchasing/figma/LINKS.md). As recomendações das decisões abertas foram aprovadas em 2026-12-18.

| Spec | Arquivo | Camada | Situação | Cobre | Depende de |
|------|---------|--------|----------|-------|------------|
| Purchasing 01 — Base de Fornecedores e Lista | [`SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md`](./completed/SPEC-01-FRONT-SUPPLIERS-LIST-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-05; rota `/estoque/fornecedores`, service, schemas | Inventory 52 |
| Purchasing 02 — Cadastrar fornecedor | [`SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md`](./completed/SPEC-02-FRONT-SUPPLIER-CREATE-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-01, F-02 | Purchasing 01, Inventory 52 |
| Purchasing 03 — Editar fornecedor: dados, situação, vendedores e Salvar único | [`SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md`](./completed/SPEC-03-FRONT-SUPPLIER-EDIT-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-01, F-02 | Purchasing 02, Inventory 52 (rev. 1) |
| Purchasing 04 — Insumos e preços no Editar | [`SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md`](./completed/SPEC-04-FRONT-SUPPLIER-ITEMS-PRICES-PURCHASING.md) | Frontend | Concluída (2026-12-18) | F-03, F-04, I-05 (origem do preço na tela) | Purchasing 03, Inventory 53 (rev. 1) |

```mermaid
flowchart LR
  I52["Inventory 52<br/>(rev. 1)"] --> P01["Purchasing 01<br/>base e lista"]
  P01 --> P02["Purchasing 02<br/>cadastrar"]
  P02 --> P03["Purchasing 03<br/>editar (Salvar único)"]
  I53["Inventory 53<br/>(rev. 1)"] --> P04["Purchasing 04<br/>insumos e preços"]
  P03 --> P04
```

Gate backend → frontend: cada spec de frontend só é **verificada contra a pilha real** quando a spec de backend que ela consome estiver implementada (01 a 03: Inventory 52; 04: Inventory 53). Até lá, a verificação usa a API simulada e registra "não verificado" para a pilha real.

**Fora desta série (sem frame):** fornecedor no detalhe do insumo (I-01, I-02) e fornecedor na Nova movimentação (I-03); cada um tem spec própria depois do design.

| Rota | Tela | Spec |
|------|------|------|
| `/compras` | Continua o placeholder "em desenvolvimento" até a Onda 2 | Purchasing 01 D1 |
| `/estoque/fornecedores` | Lista (botão "Fornecedores" na Visão Geral de Estoque; passa para Compras na Onda 3) | Purchasing 01 |
| `/estoque/fornecedores/novo` | Cadastrar | Purchasing 02 |
| `/estoque/fornecedores/:supplierId` | Editar | Purchasing 03 e 04 |

### Dependências

```mermaid
flowchart LR
  I52["Inventory 52<br/>fornecedores e vendedores"] --> I53["Inventory 53<br/>vínculo, preço e histórico"]
  I53 --> I54["Inventory 54<br/>fornecedor na Entrada,<br/>origem purchasing e contrato"]
  I52 & I53 & I54 -.-> D["Design (fase 3)"]
  D -.-> F["Specs de frontend da Onda 1 (fase 4)"]
  I54 -.-> O2["Onda 2: recebimento e estorno do pedido"]
```

### Endpoints da Onda 1

Prefixo `/api/v1/inventory`, admin e estoquista (cozinheiro `403`).

| Método e rota | Spec |
|---------------|------|
| `GET /suppliers`, `POST /suppliers` | Inventory 52 §4 |
| `GET /suppliers/{supplier_id}`, `PATCH /suppliers/{supplier_id}`, `PATCH /suppliers/{supplier_id}/status` | Inventory 52 §4 |
| `POST /suppliers/{supplier_id}/vendors`, `PATCH .../vendors/{vendor_id}`, `POST .../vendors/{vendor_id}/primary`, `DELETE .../vendors/{vendor_id}` | Inventory 52 §4 |
| `GET /suppliers/{supplier_id}/items`, `POST /suppliers/{supplier_id}/items` | Inventory 53 §4 |
| `PATCH /suppliers/{supplier_id}/items/{item_id}`, `DELETE /suppliers/{supplier_id}/items/{item_id}` | Inventory 53 §4 |
| `GET /items/{item_id}/suppliers` | Inventory 53 §4 |
| `POST /movements` (Entrada com `supplier_id`), `POST /movements/{movement_id}/reversal` (recusa `purchasing`) | Inventory 54 §4 |
| Contrato público: `post_purchase_entry`, `reverse_purchase_entry` | Inventory 54 §6.5 |

## Ondas seguintes (fora desta fase)

- **Onda 2 (pedido):** `stock_count` expõe leitura pública de consumo por ciclo validado; `purchasing` backend de pedido, rascunho, insumos importantes, recebimento e estorno.
- **Onda 3 (gestão):** recorrência, Visão Geral e Análise de preços.
- **Design:** uma sessão depois das specs de backend (skill `series`, fase 3).

## Pendências que as specs da Onda 1 resolvem ou registram

- ~~Constraint `(company_id, id)` em `inventory_items`~~: decidida na Inventory 53 (D1), com a recomendação A da pergunta Q1 (aprovada).
- Como obter consumo por ciclo no `stock_count` (parcial, estornado): conferir na spec da Onda 2; não bloqueia a Onda 1.
- Nomes finais de menu e termos na tela: ficam para o design.
- Para a Onda 2 (registrado na Inventory 54): leituras de fornecedor e preço para o pedido entram no `public.py` sob demanda; o recebimento de um item cujo fornecedor foi desvinculado ou inativado depois do pedido é recusado (`SUPPLIER_NOT_LINKED`, `SUPPLIER_INACTIVE`) e a spec do recebimento decide o que a tela oferece; índice em `stock_movements.supplier_id` se o "fornecedor da última compra" (decisão 11) ler o livro.
