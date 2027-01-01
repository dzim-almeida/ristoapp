# `backend/src/modules/dashboard/` — Painel

> O Painel do dono: os períodos e, por cima deles, os números que a Contagem, o Estoque, as Vendas e as Fichas já calculam. Só leitura.

## Propósito

O módulo escolhe o período (ciclos entre contagens completas), pede os números aos donos deles e monta as respostas da tela. Não tem tabela, SQL nem escrita, e não refaz a conta de outro módulo: soma ciclos, compara períodos e ordena. Só o Admin entra, e a empresa vem do contexto. Um ciclo com contagem incompleta fica fora de todos os números e aparece em `excluded`.

## Arquivos

| Entrada | Responsabilidade |
|---------|------------------|
| `router.py` | Rotas de `/api/v1/dashboard`, todas `GET`: `periods`, `cmv`, `items`, `dishes/chart`, `dishes`, `purchases`, `prices` e `suppliers` |
| `schemas/` | Período e referências comuns (`common`) e a resposta de cada rota (`periods`, `cmv`, `items`, `dishes`, `purchases`) |
| `services/` | `clock` (o único relógio do módulo), `timeline` (ciclos, meses, período escolhido e o anterior; funções puras), `periods` (`resolve`, o primeiro passo de toda rota, e as opções do campo), `numbers` (arredondamento, percentual e página), `groups` (conta por insumo e por grupo) e `results` (caminho do CMV, resultado por ciclo e por mês, vendas do período), puras, `cmv` (lê os módulos e monta o `GET /cmv`) `items` (as mesmas contas, por insumo), `dish_rows` (custo e CMV % de cada prato, puras), `dishes` (gráfico e lista), `scope` (que compras e perdas são do CMV do período), `prices` e `suppliers` (preço de antes e de agora, e o pago acima do menor preço, puras) e `purchases` (os dois blocos e as duas listas) |
| `constants.py` | Limites das listas e da busca |
| `errors.py` | Fábricas dos erros do módulo |
| `__init__.py` | Marca o pacote |

## Dependências

- Camadas: `router → service → public.py dos outros módulos` ([regras do backend](../../../../.agent/rules/backend-architecture.md)). Sem `database/` e sem `public.py`: ninguém consome o módulo.
- Usa `src/core` (envelopes, erros, sessão do banco).
- Depende de `auth`, `inventory`, `recipes`, `sales` e `stock_count`, sempre por `public.py`.

## Testes

`backend/tests/modules/dashboard/`. Rodar: `cd backend && uv run pytest tests/modules/dashboard`.

## Docs e specs

- [Docs do Painel](../../../../.agent/docs/dashboard/README.md): o que o módulo entrega, as decisões e a arquitetura
- [Specs do Painel](../../../../.agent/specs/dashboard/README.md): ordem, rotas e de onde vem cada dado da tela
- [Contrato da API](../../../../.agent/rules/api-contract.md): rotas, status, envelope e erros
