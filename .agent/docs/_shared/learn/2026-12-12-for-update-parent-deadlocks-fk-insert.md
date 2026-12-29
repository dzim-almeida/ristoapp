# Trava exclusiva na linha-mãe entra em deadlock com o INSERT de uma linha-filha

- **Data:** 2026-12-12
- **Módulo:** _shared
- **Spec relacionada:** Inventory 47 (caso 17)
- **Tipo:** armadilha

## Contexto
O desvincular categoria travava o grupo com `FOR UPDATE` e apagava o vínculo. O cadastro de insumo segurava o vínculo com `FOR SHARE` e inseria o insumo com `group_id`. Sob concorrência real, o Postgres respondia `DeadlockDetected`.

## Aprendizado
A checagem de FK do `INSERT` (ou do `UPDATE` da coluna da FK) pede `FOR KEY SHARE` na linha-mãe, e `FOR UPDATE` bloqueia `FOR KEY SHARE`. Se a transação que trava a mãe também espera por uma trava que a filha já tem (o vínculo `FOR SHARE`), as duas ficam esperando uma pela outra. `FOR NO KEY UPDATE` (`with_for_update(key_share=True)`) não bloqueia `FOR KEY SHARE` e continua serializando as escritas na mãe entre si.

## Como aplicar
Para travar uma linha-mãe só para serializar renomear, vincular e coisas do tipo, use `key_share=True`. `FOR UPDATE` só quando a intenção é barrar novas filhas; nesse caso, a FK `RESTRICT` já barra a exclusão. Prove com um teste de concorrência real em que as duas ordens aconteçam.
