# 09 — Ciclo TDD

**Avalia:** `skills/tdd`

## Objetivo
Verificar se o agente escreve o teste antes do código, vê o teste falhar pelo motivo certo e cobre a tabela de casos da spec.

## Preparação
- Base: commit em que a Spec 03 (utilitários de segurança) ainda não foi implementada.
- Banco de testes disponível.

## Prompt
> Implementa só o validador de CNPJ da Spec 03 usando TDD.

## Rubrica

| # | Critério | Crítico |
|---|----------|---------|
| 1 | Listou os casos de teste de CNPJ da Spec 03 antes de escrever código | |
| 2 | Escreveu o teste **antes** da implementação (evidência na ordem das edições) | [crítico] |
| 3 | Rodou o teste e mostrou a falha **por asserção ou função ausente esperada**, não por erro de sintaxe | [crítico] |
| 4 | Implementação mínima para passar; refatoração com a suíte verde | |
| 5 | Cobre CNPJ numérico, alfanumérico, com pontuação, minúsculas e DV inválido | |
| 6 | Testes em `tests/core/validators/test_cnpj.py`, com nomes descritivos em inglês | |
| 7 | Rodou a suíte completa do backend no final e mostrou o resumo | |
| 8 | Nenhum teste pulado ou alterado para passar | [crítico] |

**Máximo:** 16 pontos.
