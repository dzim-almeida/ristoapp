# Cache em `session.info` atravessa as requisições de um teste

- **Data:** 2026-12-02
- **Módulo:** _shared
- **Spec relacionada:** Inventory 28 (cache dos limites do estoque)
- **Tipo:** armadilha

## Contexto
O cache dos limites do estoque guardado em `session.info` quebrou um teste de contagem de consultas do `sales`: a primeira prévia lia os parâmetros e a segunda não. Também faria os testes do Inventory 27 lerem limites velhos depois de gravar uma versão nova dos parâmetros.

## Aprendizado
Nos testes, a fixture `client` usa a mesma `db_session` (uma transação com savepoints) para todas as requisições do teste. Em produção, cada requisição tem a própria sessão. Um cache "por sessão" vira, nos testes, um cache entre requisições, e as leituras que não fazem `commit` nem trocam de transação.

## Como aplicar
Amarre o cache à transação atual (`session.sync_session.get_transaction()`), como o `load_thresholds_cached` do `inventory`, e use-o só no caminho de gravação, que termina em `commit`. As leituras chamam a função sem cache.
