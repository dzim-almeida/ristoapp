# Dividir a suíte em processos exige manter os arquivos ordenados por pasta

- **Data:** 2026-12-30
- **Módulo:** _shared
- **Spec relacionada:** Inventory 68
- **Tipo:** armadilha

## Contexto
A suíte do backend passou a rodar em 4 processos, um banco de testes para cada, com os arquivos distribuídos pela duração.

## Aprendizado
Com arquivos de pastas diferentes intercalados na linha de comando (`a/test_1.py b/test_2.py a/test_3.py`), o pytest perde o `conftest.py` da pasta ao voltar a ela. Os testes falham com `fixture '...' not found`, embora passem sozinhos.

## Como aplicar
Ordene por caminho a lista de cada processo antes de chamar o pytest. Cada processo precisa do próprio banco (`TEST_DATABASE_URL`), porque os testes com `commit` real se atrapalham no mesmo banco.
