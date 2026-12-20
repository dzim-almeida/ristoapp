# Design de Fornecedores parou nas três telas principais; os estados ficam para a implementação

- **Data:** 2026-12-18
- **Módulo:** purchasing
- **Spec relacionada:** Inventory 52 e 53 (backend); spec de frontend de Fornecedores (a escrever)
- **Tipo:** decisão

## Contexto
Sessão de design de Fornecedores (skill `series`, fase 3). O usuário aprovou a Rodada 1 (Lista, Cadastrar, Editar) e encerrou o design sem a Rodada 2 de estados.

## Aprendizado
Só há frame para as três telas padrão (`figma/LINKS.md`). Vazio, carregando, erro, sem permissão, busca sem resultado, inativo, validação, diálogos (preço, desvincular, inativar, sair sem salvar) e alterações pendentes **não têm frame**: a implementação monta com os padrões do sistema (`Base*`, estados das outras listas). O Editar é um formulário único com "Salvar alterações", o que pede uma rota de gravação única e transacional que as specs 52 e 53 ainda não têm.

## Como aplicar
Na fase 4, a spec de frontend lista esses estados como "sem frame" com o desenho mínimo (skill `series` §6.4), e a revisão das specs 52/53 inclui a rota de gravação única antes da spec de frontend.
