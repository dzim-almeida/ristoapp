# Dados de verificação local — o que cada tela precisa para ser testada

**Para quê:** o agente verifica e corrige as telas no localhost (ver `@/skills/verify/SKILL.md`). Sem dados, as tabelas mostram só o estado vazio e os filtros, modais de detalhe e a pré-visualização de etiqueta não podem ser medidos. Este documento lista os dados mínimos, como criá-los pela API e o que já existe no banco local.

**Regras:** os dados são fictícios (`@example.com`, nomes de teste, CNPJ de exemplo). Nenhuma senha vai para este arquivo. A senha da conta de teste fica fora do repositório, com o responsável pela verificação.

---

## 1. Contas e empresa

| Papel | Uso | Como criar |
|-------|-----|------------|
| `admin` | Verificar tudo (Equipe, Categorias, Fichas, Produção) | `POST /api/v1/auth/register` (campos: `name`, `email`, `phone`, `password`, `trade_name`, `cnpj`, `accept_terms: true`) |
| `stockist` | Estoque e movimentações sem acesso a Equipe | `POST /api/v1/team/members` com `{email, name, phone: null, role: "stockist"}` (a senha provisória volta na resposta) |
| `cook` | Produção sem edição de estoque | Igual ao `stockist`, com `role: "cook"` |

- **Login de API:** `POST /api/v1/auth/login` com `{email, password}`; o `access_token` vem em `data`.
- **Cookies:** o refresh é de uso único. Reusar um refresh já girado devolve 409 e derruba a sessão. Faça login de novo antes de cada verificação.
- **CNPJ de teste** que passa na validação: `04.252.011/0001-10`. O `11.222.333/0001-81` já está registrado no banco local.

## 2. Estoque (`inventory`)

| Dado | Por que a tela precisa | Payload mínimo |
|------|------------------------|----------------|
| Categorias de insumo (3+) | Tabela de categorias, filtros de categoria, ENH-002 | `POST /api/v1/inventory/categories` `{name}` |
| Insumos brutos (5+) com nomes longos | Tabela de insumos, ENH-001, ISSUE-002 (filtros) | `POST /api/v1/inventory/items` com `{name, category_id, unit, min_stock, max_stock, packages: [], initial_stock: {quantity, unit}, initial_cost: {unit_price}}` |
| Insumos com estoque abaixo do mínimo | Card "Abaixo do mínimo", filtro de nível | `min_stock` acima de `initial_stock.quantity` |
| Insumos com lote (2+ por insumo) | Detalhe do insumo, lotes, ISSUE-008 | Entrada de movimento de tipo `purchase` (ver `movements`); ainda não validado |
| Insumo semi-preparado (1+) | Filtro "Insumo semi-preparado", ISSUE-002 | **Ainda não criado pelo script.** Sub-receita já gera um insumo semi-preparado; confirme na tela antes de contar com ele |
| Modos de conservação (2+) | ISSUE-004, ISSUE-005, validade de fichas | `POST /api/v1/inventory/conservation-modes` `{name, temperature_range, default_shelf_life: {value, unit}, max_shelf_life}` (unit: `hours` ou `days`) |

**Já existe no banco local:** categoria "Laticinios Teste" e três insumos "Queijo Mussarela Teste", "Farinha de Trigo Teste" e "Tomate Italiano Teste" (todos em kg, custo 12,50). Não há insumo inativo, semi-preparado nem lote.

## 3. Fichas técnicas (`recipes`)

| Dado | Por que a tela precisa | Payload mínimo |
|------|------------------------|----------------|
| Categorias de ficha (2+) | ISSUE-003, categorias de ficha, ENH-003 | `POST /api/v1/recipes/categories` `{name}` |
| Sub-receita (1+) | Formulário com "Modo de preparo" e "Tempo de preparo" (ISSUE-006/007) | `POST /api/v1/recipes/recipes` com `recipe_type: "sub_recipe"`, `name`, `category_id`, `control_unit`, `yield_quantity`, `portions` e `items` |
| Prato final (3+) | Lista de fichas, cards de CMV e lucro, filtros (ISSUE-003, ENH-005) | `recipe_type: "final_dish"`, `name`, `category_id`, `items` |
| Fichas inativas (1+) | Filtro de status | `PATCH /api/v1/recipes/recipes/{id}/status` com `{is_active: false}` |

**Criado pelo script** (`backend/scripts/seed_verification.py`), validado pela API: sub-receita "Molho de Tomate Teste" (com modo de conservação e insumo com fator de correção) e prato "Pizza Margherita Teste".

## 4. Produção (`production`)

| Dado | Por que a tela precisa | Como obter |
|------|------------------------|------------|
| Ordens de produção (3+), em status variados | Visão geral, tabela de OPs (ENH-007), filtros (ISSUE-008) | **Parcial:** o script cria uma OP concluída. Pendente e cancelada, pela tela |
| Lote concluído com validade e etiquetas | Pré-visualização da etiqueta (ENH-008), tabela de lotes (ISSUE-009) | **Criado pelo script:** OP "Molho de Tomate Teste" concluída, com lote. Etiquetas ainda pela tela |
| Separação de insumo pendente | Modal "Separar insumo" (ISSUE-010) | Pela tela, com uma OP pendente |

**Pré-requisito:** sem estoque de insumo suficiente, a OP não sai. Dê entrada de estoque antes.

## 5. Movimentações (`transactions`)

| Dado | Por que a tela precisa | Como obter |
|------|------------------------|------------|
| Entradas, saídas, perdas e ajustes (4+) | **Parcial:** o script cria uma perda e uma compra (ambas uma única vez) |
| Entradas, saídas, perdas e ajustes (4+) (restante) | Lista, detalhe do lançamento (ISSUE-011), filtros de tipo e origem | Pela tela "Nova Movimentação" ou `POST /api/v1/inventory/movements` (payload em `inventory/schemas/movements.py`) |
| Um estorno | Card "Estornos realizados" | Estornar um lançamento |

## 6. Equipe (`team`)

- **Já existe:** administrador (conta de teste) e um estoquista pendente de ativação (`estoque.teste@example.com`).
- **Falta:** um colaborador ativo com cargo `cook` e um ativo com `stockist`, para medir os modais de cargo, desativação e senha (ISSUE-013).

---

## 7. Como o agente usa estes dados

1. Confirmar que o backend responde (`curl http://localhost:8000/health`) e que as migrações do banco batem com o código (ver a observação sobre `f0803b682216` no relatório da rodada).
2. Subir o frontend com a configuração `frontend-api` (`.claude/launch.json`), que define `VITE_API_BASE_URL`.
3. Fazer login de API fresco por verificação e medir com o script de auditoria (overflow, colunas fixas, modais, estados vazios).

## 8. Como rodar o script e lacunas

```bash
SEED_EMAIL=<admin> SEED_PASSWORD=<senha> uv run --directory backend python scripts/seed_verification.py
```

- Pede uma conta admin já existente. A senha vem do ambiente, nunca do arquivo.
- Idempotente: rodar de novo não duplica categorias, insumos, fichas, perdas, compras nem OPs. Uma OP pendente é concluída na rodada seguinte.
- Lacunas: insumo semi-preparado, OP pendente/cancelada, separação, estornos e colaboradores ativos por cargo ainda não entram no script.

### Catálogo de demonstração (`seed_demo.py`)

`backend/scripts/seed_demo.py` monta 20 insumos, 3 fornecedores com preços, 3 sub-receitas e 5 pratos, com estoque inicial, para testar compras, contagens, produção e vendas pela tela. Foi feita para rodar também contra um destino remoto: nesse caso exige `https` e pede o nome da empresa antes de gravar. Use só numa empresa criada para teste. **Quem roda contra produção é o usuário, nunca o agente** (`@/AGENT.md` §6.3).

```bash
python backend/scripts/seed_demo.py --api https://<backend>/api/v1 --email <admin>
```
