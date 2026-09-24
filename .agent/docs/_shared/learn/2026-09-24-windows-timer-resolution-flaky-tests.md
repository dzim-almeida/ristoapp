# Não medir "não bloqueia o event loop" com `sleep` curto: no Windows é instável

- **Data:** 2026-09-24
- **Módulo:** _shared
- **Spec relacionada:** SPEC-03 (auth)
- **Tipo:** armadilha

## Contexto
Um teste contava ticks de `asyncio.sleep(0.001)` enquanto o Argon2 rodava. Passou na primeira vez e falhou em 2 de 5 execuções depois.

## Aprendizado
No Windows, a resolução do timer é de cerca de 15 ms, e `sleep(0.001)` dura bem mais que 1 ms. Contar ticks depende da velocidade da CPU.

## Como aplicar
Para provar que algo sai do event loop, registre `threading.get_ident()` dentro da função executada e compare com a thread do loop. Rode testes novos que envolvem tempo algumas vezes antes de concluir.
