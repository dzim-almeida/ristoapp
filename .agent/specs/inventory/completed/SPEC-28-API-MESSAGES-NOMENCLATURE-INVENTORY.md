# Inventory 28 — Mensagens de erro do backend com a nomenclatura nova

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-12-10) |
| Camada       | Backend (FastAPI) |
| Dependências | Inventory 27 |
| Bloqueia     | — |
| Referência   | [ADR-002](../../../docs/inventory/adr/ADR-002-NOMENCLATURA-DE-INSUMOS-E-FICHAS.md) §2.5 |

## 1. Objetivo

As mensagens de erro que chegam à tela falavam "insumos brutos", "semi-preparados", "prato final" e "sub-receita". Passam a usar o vocabulário do ADR-002.

## 2. Escopo

**Dentro do escopo:** só o texto das mensagens (PT-BR, exibido ao usuário). Fica registrado como exceção do `AGENT.md` §7 ("código de produção fora de Arquivos afetados"): as mensagens moram nos `errors.py` de quatro módulos, e o ADR-002 autoriza a troca.

**Fora do escopo:** códigos de erro, rotas, schemas, a categoria "Semi-preparados" gravada no banco (é dado, não mensagem).

## 3. Arquivos afetados

| Arquivo | Mensagem |
|---------|----------|
| `backend/src/modules/inventory/errors.py` | "Só insumos comprados podem ser itens de revenda."; "Este insumo é de uma produção. Altere-o pela ficha técnica."; "Insumos produzidos não recebem entrada por compra."; "Só insumo produzido é separado." |
| `backend/src/modules/sales/errors.py` | "Escolha uma ficha ativa de prato."; "Escolha um insumo comprado ativo."; "Só insumos comprados ativos em unidades (un) podem ser itens de revenda." |
| `backend/src/modules/recipes/errors.py` | "A composição passa do limite de N níveis de produções."; "Prato rende sempre 1 prato." |
| `backend/src/modules/production/errors.py` | "Só processos abrem ordem de produção."; "Separe os produzidos antes de concluir." |
| testes do backend e do frontend que citam o texto | atualizados junto |

## 4. Decisões desta spec

1. **"Processo" na abertura de ordem**, como na tela Nova Produção; "produção" nas mensagens de ficha e de estoque, como nas telas de ficha técnica.

## 5. Critérios de aceite

- [x] Nenhum `errors.py` cita "bruto", "semi-preparado", "prato final" ou "sub-receita" em texto de mensagem.
- [x] A suíte completa do backend e a do frontend passam.
