# Dashboard 06 — O exemplo completo (testes)

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (só testes e documentos) |
| Dependências | Dashboard [01](./completed/SPEC-01-FOUNDATION-PERIODS-DASHBOARD.md), [02](./completed/SPEC-02-CMV-DASHBOARD.md), [03](./completed/SPEC-03-ITEMS-LIST-DASHBOARD.md), [04](./completed/SPEC-04-DISHES-DASHBOARD.md) e [05](./completed/SPEC-05-PURCHASES-DASHBOARD.md) |
| Bloqueia     | [Stock-Count 62](../stock-count/SPEC-62-ENABLE-SALES-COMPARISON-STOCK-COUNT.md), que fecha o lote |
| Referência   | [Especificação](../../docs/dashboard/ESPECIFICACAO-DO-MODULO.md) §10; Figma telas 1, 2 e 5 |

---

## 1. Objetivo

Provar que o Painel responde os números do exemplo que o usuário aprovou. Um restaurante de teste com o mês de novembro do exemplo, no banco, e as respostas da API comparadas com a tabela, com e sem vendas. A suíte inteira do backend roda na spec seguinte, com as vendas ligadas.

## 2. Escopo

**Dentro do escopo:** o cenário, os testes e os documentos do módulo.
**Fora do escopo:** código de produção. Defeito achado aqui se corrige na spec dona, com teste e nota de revisão.

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/tests/modules/dashboard/november_world.py` | criar | O cenário da §6 |
| `backend/tests/modules/dashboard/test_dashboard_november.py` | criar | §10 |
| `.agent/docs/dashboard/{SUMMARY,CHANGELOG}.md`, `PLANO-DOS-LOTES.md`, `ARQUITETURA.md` | criar ou alterar | Situação do lote 2 |

## 4. Contrato da API

Nenhuma mudança.

## 5. Schemas

Nenhum.

## 6. Especificação técnica

Contagens completas em 12/10, 26/10 (CT-0015), 09/11 (CT-0018) e 03/12/2026 (CT-0021), criadas pela API e com o corte movido, como em `cycle_world.py`, mas em **datas fixas**. A de 12/10 fecha o ciclo de outubro, que é o "Antes" dos preços. Os códigos CT dependem da ordem de criação: o teste compara os que a API gerou.

### 6.1. Grupos, por ciclo (R$)

| Grupo | Em 26/10 | Compras 1 | Em 09/11 | Compras 2 | Em 03/12 | CMV 1 | CMV 2 | CMV |
|---|---|---|---|---|---|---|---|---|
| Carnes | 7.700 | 6.800 | 7.300 | 12.600 | 7.400 | 7.200 | 12.500 | 19.700 |
| Bebidas | 4.100 | 2.700 | 4.200 | 4.900 | 4.500 | 2.600 | 4.600 | 7.200 |
| Hortifrúti | 1.900 | 2.400 | 1.900 | 4.400 | 2.100 | 2.400 | 4.200 | 6.600 |
| Laticínios | 2.100 | 2.100 | 2.000 | 3.800 | 2.100 | 2.200 | 3.700 | 5.900 |
| Secos | 3.100 | 1.300 | 3.000 | 2.400 | 3.300 | 1.400 | 2.100 | 3.500 |
| Preparos | 1.300 | — | 1.200 | — | 1.100 | 100 | 100 | 200 |
| **Total** | **20.200** | **15.300** | **19.600** | **28.100** | **20.500** | **15.900** | **27.200** | **43.100** |

Preparos: produzido 3.300 e 5.800, saiu 3.400 e 5.900. Limpeza, fora do CMV: compras de 800 e 1.500.

### 6.2. Caminho, por ciclo (R$)

| Parte | Ciclo 1 | Ciclo 2 | Novembro |
|---|---|---|---|
| Vendas | 11.210 | 18.390 | 29.600 |
| Produção | 3.400 | 5.900 | 9.300 |
| Perdas | 500 | 1.000 | 1.500 |
| Não explicado | 790 | 1.910 | 2.700 |
| Previsto pelas fichas | 14.596 | 24.290 | 38.886 |
| Faturamento | 50.160 | 84.480 | 134.640 |

O previsto tem os preparos vendidos nos pratos (3.386 e 5.900). Perdas por causa, ciclo 1 e ciclo 2: Estragou 170 e 350; Erro de preparo 110 e 230; Sem causa 70 e 150; Queda ou quebra 70 e 140; Outro 50 e 80; Contaminação 30 e 50. Nenhuma perda é de preparo.

### 6.3. Compras de novembro por fornecedor (R$)

| Fornecedor | Total | Do que |
|---|---|---|
| Boi Bom | 17.200 | Filé mignon, 84 kg a 67,00 (5.628), e outras carnes |
| Distribuidora Norte | 7.600 | Muçarela, 20 kg a 36,00 (720), e bebidas |
| Hortifrúti Serra | 6.800 | Tomate, 95 kg a 8,10 (769,50), e outros |
| Laticínios Vale | 5.100 | Muçarela, 40 kg a 39,00 (1.560), e outros laticínios |
| Casa dos Grãos | 2.600 | Secos |
| Outros três | 2.200 | Carnes, bebidas, secos e laticínios |
| Sem fornecedor | 1.900 | Idem |

Só a muçarela é comprada de dois fornecedores. No ciclo de outubro: filé a 62,00, muçarela a 34,50 e tomate a 6,20.

### 6.4. Pratos

Preço do cardápio e custo de uma unidade: Filé à parmegiana 61,90 e 21,50; Picanha na chapa 97,90 e 38,00; Risoto de camarão 78,90 e 27,40; Hambúrguer da casa 39,00 e 11,20; Salada Caesar 34,00 e 8,10. Vendidos: 312, 148, 121, 286 e 198. As linhas de venda por insumo são gravadas à mão, com os valores da §6.2: elas e o custo dos pratos não precisam bater entre si.

## 7. Decisões desta spec

| # | Decisão | Motivo |
|---|---------|--------|
| D1 | Datas fixas de 2026 | O mês do ciclo depende do calendário. São todas passadas, então o teste não vence |
| D2 | O total de novembro no CMV acima do previsto é **9,8%** | É o resultado da conta exata. O Figma (tela 3) mostra 9,7%, montado com valores já arredondados |
| D3 | A especificação §10 lista "Outros R$ 4.800"; o teste usa a divisão do Figma | O Figma separou Casa dos Grãos (2.600) e Outros 3 (2.200): a mesma soma |

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [ ] Todos os números da especificação §10 iguais aos das respostas, com 1 casa nos percentuais.
- [ ] Os casos com e sem vendas fixam a chave (Stock-Count 70 §6.4).
- [ ] Só este arquivo de teste roda aqui; a suíte completa é da Stock-Count 62.
- [ ] `python3 .agent/tools/check_harness.py` sem achados.

## 10. Casos de teste

| # | Caso | Esperado |
|---|------|----------|
| 1 | `GET /periods?period=month&month=2026-11` | 2 ciclos, 26/10 a 03/12 |
| 2 | `GET /cmv`, números do topo | 43.100 · 20.500 · 43.400 · 1.500 |
| 3 | Grupos | A tabela da especificação, com 45,7 · 16,7 · 15,3 · 13,7 · 8,1 · 0,5 e 36,1 · 22,0 · 10,2 · 10,2 · 16,1 · 5,4 |
| 4 | Preparos | Inicial 1.300, produzido 9.100, saiu 9.300, final 1.100, CMV 200 |
| 5 | Limpeza | Só em `outside`, 2.300 |
| 6 | Caminho com vendas ligadas | 29.600 · 9.300 · 1.500 · 2.700 |
| 7 | Caminho com vendas desligadas | Vendas nula; 9.300 · 1.500 · 32.300 |
| 8 | Perdas por causa | 520 · 340 · 220 · 210 · 130 · 80, nesta ordem |
| 9 | Resultado por ciclo, com vendas | 32,2 e 31,7; 10,7 e 8,2; estoque 20.500 e 19.600 |
| 10 | Resultado por ciclo, sem vendas | 27.200 (24 dias) e 15.900 (14 dias), sem percentuais |
| 11 | Pratos | Os cinco, com custo, CMV % e vendidos |
| 12 | Preços | Filé 420,00, muçarela 210,00, tomate 180,50, nesta ordem |
| 13 | Fornecedores | A tabela da §6.3, com 39,6 · 17,5 · 15,7 · 11,8 · 6,0 · 5,1 · 4,4, e R$ 120 pagos acima do menor preço, da muçarela |
| 14 | `GET /cmv?period=last_cycle` | 27.200 · 20.500 · 28.100 · 1.000 e o caminho 18.390 · 5.900 · 1.000 · 1.910 |
| 15 | O CMV de cada ciclo em `GET /stock-count/cmv` | 15.900 e 27.200 |
