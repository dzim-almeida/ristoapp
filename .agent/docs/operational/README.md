# 📟 Operational — RistoApp

Série **Operational** (`@/specs/operational/`): o dispositivo compartilhado da cozinha. O admin cadastra um aparelho, a cozinha o pareia com um código de uso único e vários cozinheiros passam a usá-lo sem login de usuário. Cada cozinheiro se identifica por um PIN de 4 dígitos, só nas ações que alteram o estoque de forma irreversível.

> Rascunho criado pelo agente ao fechar a série (módulo novo pede `README.md`, ver `@/docs/README.md`). O time pode reescrevê-lo.

## Princípios

Os números são as decisões do [`ACORDO.md`](./ACORDO.md), que as specs citam.

- **O aparelho tem rotas próprias** em `/api/v1/operational` (decisão 51) e fala só com elas. As rotas do app web não mudam nem aceitam o cookie do aparelho (decisão 52).
- **Pareamento por código de uso único.** O token do aparelho vai em cookie HttpOnly, com checagem de origem (decisões 4, 5 e 38). O token é conferido no banco a cada requisição.
- **Dois níveis de autoria.** Gravação com **cozinheiro declarado**, sem PIN (decisão 50), e ação **protegida**, com cozinheiro e PIN. O PIN só é pedido onde o efeito no estoque não tem volta.
- **Bloqueio progressivo.** O contador de erros de PIN roda em transação própria, para o erro não desfazer o incremento (decisões 14 e 24). O admin vê os bloqueios dos últimos 7 dias (decisão 26).
- **O operacional não duplica regra de negócio.** As leituras e gravações do aparelho chamam o `public.py` de `inventory`, `recipes` e `production`. O contrato de leitura do tenant é um `Protocol` no `core` (decisão 29).
- **Uma tela serve o app e o aparelho.** O `meta.device` da rota escolhe o serviço, as chaves de cache e as rotas. No aparelho nada lê a sessão de usuário.

## O que tem nesta pasta

| Arquivo | O que é |
|---------|---------|
| [`ACORDO.md`](./ACORDO.md) | Decisões numeradas do planejamento: entidade e pareamento, permissões, PIN, bloqueio, autoria, telas |
| [`SUMMARY.md`](./SUMMARY.md) | Estado atual: o que está pronto, arquivos principais, como integrar e pendências |
| [`CHANGELOG.md`](./CHANGELOG.md) | Histórico por spec concluída |
| [`figma/`](./figma/LINKS.md) | Links dos frames e SVGs de PIN e seleção de usuário |
| [`previews/`](./previews/README.md) | Telas em HTML estático usadas como referência de fluxo |

## Onde está o código

- Backend: [`backend/src/modules/operational/`](../../../backend/src/modules/operational/README.md)
- Frontend: [`frontend/src/features/operational/`](../../../frontend/src/features/operational/README.md), mais `shared/api/device.ts` e os blocos `PinInput`, `PinPad`, `OperatorStrip` e `OperatorGrid` de `shared/components/`
- Produção e fichas no aparelho vivem nas features `production` e `recipes` (pasta `device/`), por causa da regra de imports do frontend
- Mapa completo: [`CODEMAP.md`](../../CODEMAP.md)
- Specs: [`@/specs/operational/`](../../specs/operational/README.md)
