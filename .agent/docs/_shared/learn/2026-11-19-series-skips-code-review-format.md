# Numa série longa, a revisão "de cabeça" substitui a skill `code-review` e deixa defeitos passarem

- **Data:** 2026-11-19
- **Módulo:** _shared
- **Spec relacionada:** série do `sales` (Inventory 23 a Sales 09)
- **Tipo:** armadilha

## Contexto
Na série de 12 specs de backend, com um commit por spec, cada spec foi concluída com uma revisão própria do diff (tenant, travas, transações), sem abrir a skill nem entregar a saída da §3. O usuário perguntou se o code-review tinha sido feito: não tinha, no formato exigido.

## Aprendizado
A revisão informal olhou só o que já estava na cabeça (concorrência, isolamento) e não reabriu o contrato dos outros módulos. A revisão formal, feita depois sobre a série, achou dois defeitos importantes que todos os testes deixaram passar (busca que não casava o código; resposta 500 depois de gravar) e um `LIKE` sem escapar. O passo da skill `doc` §6 ("`code-review` executada, sem achados bloqueantes") não é cumprido por uma revisão que não segue a checklist.

## Como aplicar
Em toda spec, antes do commit: abra `skills/code-review/SKILL.md`, percorra a §2 inteira sobre o diff da spec e entregue a saída no formato da §3 ao usuário (ou registre-a na nota de revisão da spec). Em série, isso entra no roteiro de cada passo, não só no fim. Ao reaproveitar uma função de listagem de outro módulo, confira no repository dele o que a busca casa e quantas páginas ela devolve.
