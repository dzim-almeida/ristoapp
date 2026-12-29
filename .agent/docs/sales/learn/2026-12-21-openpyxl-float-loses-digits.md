# O `openpyxl` grava float com 16 dígitos: para um `.xlsx` igual ao do caixa, grave o texto com tipo numérico

- **Data:** 2026-12-21
- **Módulo:** sales
- **Spec relacionada:** Sales 02 (Revisão 2)
- **Tipo:** armadilha

## Contexto
A amostra `.xlsx` do caixa saiu de `docs/sales/anexos/`, e os testes passaram a montá-la com o `openpyxl` a partir das linhas do CSV. O caso 02 (`.xlsx` igual ao CSV, célula a célula) falhou em 19 células dos acumulados, como `3180.3199999999997`, que voltavam `3180.32`.

## Aprendizado
O `openpyxl` escreve todo número (`float` ou `Decimal`) com `"%.16g"`, e o caixa exporta com 17 dígitos. Um valor `str` numa célula com `data_type = "n"` é gravado como veio, e a leitura (`data_only=True`) devolve o mesmo `float` do arquivo original.

## Como aplicar
Ao gerar planilha de teste que precisa reproduzir um arquivo real, passe o texto do número e marque `cell.data_type = "n"` (como em `tests/modules/sales/sales_sample.py`). Compare com o original célula a célula (valor e tipo) antes de trocar a fixture.
