# Specs do Modo Operacional (`operational`) — RistoApp

Índice das specs do Dispositivo Operacional e do Modo Operacional. O acordo, com as decisões numeradas, está em [`../../docs/operational/ACORDO.md`](../../docs/operational/ACORDO.md). Os previews de tela estão em [`../../docs/operational/previews/`](../../docs/operational/previews/README.md).

## Premissas transversais (valem para todas as specs)

1. **Os previews são inspiração, não versão final.** Eles estão inconsistentes com o design final desejado. Na implementação, cada tela é verificada contra o sistema de design (tokens do `style.css`, componentes de `shared/components/`) e contra o comportamento descrito na spec. Não se copia HTML, SVG nem classes dos previews.
2. **Responsividade obrigatória.** As telas são pensadas para tablet e celular, com verificação em tempo real nos tamanhos de referência (§ abaixo). Desktop também funciona, com layout adaptado.
3. **Teclado na tela só em dispositivos de toque.** O teclado numérico de PIN na tela aparece somente quando a mídia `(pointer: coarse)` casa (tablet e celular). Em computadores, o PIN é digitado no teclado físico, em um campo mascarado com `inputmode="numeric"`. Nunca há teclado na tela em desktop.
4. **Verificação de design em tempo real.** Cada spec de frontend tem um critério de aceite de verificação no navegador (skill `verify`) em, no mínimo: celular 390 × 844, tablet na vertical 768 × 1024, tablet na horizontal 1280 × 800 e desktop 1440 × 900. A tela não pode ter rolagem horizontal em nenhum deles.
5. **Componentes reutilizáveis em `shared/`.** Teclado de PIN, faixa de seleção e os controles visuais vivem em `shared/components/` como componentes apresentacionais (recebem dados por props, não chamam API nem store), porque `shared/` não importa de `features/`. A composição com serviços e store fica em `features/operational` e `features/production`.

## Mapa

| Spec | Arquivo | Camada | Situação | Depende de |
|------|---------|--------|----------|------------|
| Operational 01 | [`SPEC-01-DEVICE-OPERATIONAL.md`](./SPEC-01-DEVICE-OPERATIONAL.md) | Backend | Backlog | — |
| Operational 02 | [`SPEC-02-PIN-OPERATIONAL.md`](./SPEC-02-PIN-OPERATIONAL.md) | Backend | Backlog | 01 |
| Operational 03 | [`SPEC-03-ACTION-CONTRACT-OPERATIONAL.md`](./SPEC-03-ACTION-CONTRACT-OPERATIONAL.md) | Backend | Backlog | 01, 02 |
| Operational 04 | [`SPEC-04-RESPONSIBLE-OPERATIONAL.md`](./SPEC-04-RESPONSIBLE-OPERATIONAL.md) | Backend | Backlog | 03 |
| Operational 05 | [`SPEC-05-PROTECTED-ACTIONS-OPERATIONAL.md`](./SPEC-05-PROTECTED-ACTIONS-OPERATIONAL.md) | Backend | Backlog | 04 |
| Operational 06 | [`SPEC-06-FRONT-DEVICE-ADMIN-OPERATIONAL.md`](./SPEC-06-FRONT-DEVICE-ADMIN-OPERATIONAL.md) | Frontend | Backlog | 01, 02 |
| Operational 07 | [`SPEC-07-FRONT-MY-PIN-OPERATIONAL.md`](./SPEC-07-FRONT-MY-PIN-OPERATIONAL.md) | Frontend | Backlog | 02 |
| Operational 08 | [`SPEC-08-FRONT-DEVICE-MODE-OPERATIONAL.md`](./SPEC-08-FRONT-DEVICE-MODE-OPERATIONAL.md) | Frontend | Backlog | 03, 05 |

```mermaid
graph LR
  S01 --> S02 --> S03 --> S04 --> S05
  S01 --> S06
  S02 --> S06
  S02 --> S07
  S03 --> S08
  S05 --> S08
```

## Observação de módulo

As specs 04 e 05 alteram arquivos dos módulos `production` e `inventory`. A skill `spec` (§2.4) manda a mudança de outro módulo ficar na spec desse módulo. Elas ficam nesta série para manter o roteiro único, e cada uma lista os arquivos alheios em "Arquivos afetados". Ponto para decisão do usuário.
