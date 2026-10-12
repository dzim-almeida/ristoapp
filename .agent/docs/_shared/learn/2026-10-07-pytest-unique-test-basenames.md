# Arquivos de teste do backend precisam de nome único em toda a pasta `tests/`

- **Data:** 2026-10-07
- **Módulo:** _shared
- **Spec relacionada:** Inventory 01
- **Tipo:** armadilha

## Contexto
A spec pedia `tests/modules/inventory/test_models.py`. O arquivo passava sozinho, mas a suíte completa parou na coleta com "import file mismatch".

## Aprendizado
O pytest roda no modo de import padrão (`prepend`) e as pastas de teste não têm `__init__.py`: dois arquivos com o mesmo nome em pastas diferentes (`auth/test_models.py` e `inventory/test_models.py`) viram o mesmo módulo `test_models`. Rodar só a pasta do módulo não acusa o problema.

## Como aplicar
Ao escrever ou implementar uma spec, confira se o nome do arquivo de teste já existe: `find backend/tests -name "test_*.py" -printf "%f\n" | sort | uniq -d`. Use nomes com o assunto do módulo (`test_category_models.py`, `test_item_models.py`).
