# Tabela nova do módulo quebra o teste que conta as tabelas

- **Data:** 2026-12-31
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 64
- **Tipo:** armadilha

## Contexto
A Stock-Count 64 criou a tabela `stock_count_review_drafts`. Os testes dos arquivos alterados passaram, mas o CI da `develop` ficou vermelho: `test_stock_count_foundation.py` conta quantas tabelas `stock_count_*` estão registradas e ainda esperava 14.

## Aprendizado
Esse teste não importa o model novo nem aparece no diff, então rodar só os testes dos arquivos tocados não o alcança.

## Como aplicar
Ao criar ou remover uma tabela `stock_count_*`, atualize a contagem em `backend/tests/modules/stock_count/test_stock_count_foundation.py` e rode esse arquivo junto com os testes da spec.
