# Plano fechado em conversa: conferir contra o código antes de virar ADR

- **Data:** 2026-11-30
- **Módulo:** stock-count
- **Spec relacionada:** nenhuma (ADR-001 e acordo da baixa)
- **Tipo:** armadilha

## Contexto
A análise da baixa por contagem dizia "viável, sem bloqueio de arquitetura". A primeira ADR foi escrita só a partir dela. A leitura do código, pedida depois pelo usuário, achou quatro falhas (baixa em dobro, custo da OP, falta de estorno, livro sem data do fato), e a ADR afirmava que duas funções não dependiam da separação quando dependem.

## Aprendizado
Documento de análise não é fonte sobre o código. Na ADR, motivo de descarte e dependência entre funções só entram com fonte; sem fonte, escreva "motivo não registrado".

## Como aplicar
Antes da ADR ou do acordo, abra o corpo das funções que o plano muda (não só as assinaturas) e teste cada regra com um exemplo numérico: duas contagens do mesmo insumo, compra depois da medição, OP aberta na hora da contagem.
