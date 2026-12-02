# Operational 07 — "Meu PIN": cadastro e troca na conta pessoal

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2026-11-13) |
| Camada       | Frontend (Vue 3 + TypeScript) |
| Dependências | Operational 02, UI 11 |
| Bloqueia     | — |
| Referência   | [acordo](../../../docs/operational/ACORDO.md) decisões 18 a 22, 24, 37; [previews](../../../docs/operational/previews/README.md) (`svg/21` a `svg/23`) |

> **Revisão 1 (2026-11-13):** alinhada à revisão 1 do acordo. Rota `PUT /api/v1/operational/me/pin`. A mensagem de bloqueio removido vem do campo `unlocked` da resposta (spec 02). Conta com senha provisória é orientada a trocar a senha antes. O `PinPad` e o `PinInput` são reaproveitados pela Production 19.

> **Revisão 2 (2026-11-13):** `PinInput`, `PinPad` e `useTouchInput` saíram desta spec para a [UI 11](../../components/completed/SPEC-11-PIN-INPUT-PAD-UI.md), da série UI (skill `spec` §2.4). Esta spec só os usa.

> **Revisão 3 (2026-11-13):** implementação.
> - **"Minha conta" não existia:** a rota-mãe `minha-conta` (título "Minha conta") nasce aqui, com a filha `meu-pin` (`roles: ['cook']`). O item "Meu PIN" aparece no menu do usuário a partir de `meta.accountMenu`, filtrado por papel como a barra lateral (`AppUserMenu.vue` e `navigation.ts`, fora da lista).
> - **Teclado na tela:** um `PinPad` só em toque digita no campo de PIN ativo; o quarto dígito do novo PIN passa para a confirmação. No desktop, só o `PinInput` com o teclado físico.
> - **Erros:** `INVALID_PASSWORD` vai para o campo senha e os PINs ficam. A conta com senha provisória não chega a esta tela (o login só oferece a troca de senha), e o backend recusa com o mesmo `INVALID_PASSWORD`.
> - **Senha fora do cache:** a mutação não devolve nada (`gcTime: 0`, `reset()`), e o resultado vai para uma ref, como no `useMemberActions`.
> - Fora da lista: `composables/useMyPin.ts`, `constants.ts`, `shared/layout/MainLayout/AppUserMenu.vue`, `navigation.ts`.
> - Verificação no app com o backend local, como cozinheiro: PIN salvo, mensagem "PIN atualizado." e campos limpos; 390 × 844 com toque (teclado na tela, coluna única), 768 × 1024, 1280 × 800 e 1440 × 900 sem teclado e sem rolagem horizontal. A abertura do menu do usuário no navegador não foi conferida (painel oculto); o teste de componente cobre o item só para `cook`.

## 1. Objetivo

Tela na conta pessoal do cozinheiro para cadastrar e trocar o PIN de 4 dígitos, pedindo a senha da conta. A tela é só para papel `cook`.

## 2. Escopo

**Dentro do escopo**
- Rota `Minha conta › Meu PIN`, restrita a `cook` (`meta.roles: ['cook']`).
- Formulário com senha da conta, novo PIN e confirmação.
- Entrada do PIN que muda conforme o dispositivo: teclado na tela só em toque, campo com teclado físico em desktop.
- Estados: salvando, senha incorreta, sucesso.

**Fora do escopo**
- Verificação do PIN em ações: Production 19.
- Recuperação de senha: pós-MVP (acordo, P8).

## 3. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `frontend/src/features/operational/route.ts` | alterar | Rota `minha-conta/meu-pin`, `roles: ['cook']` |
| `frontend/src/features/operational/views/MyPinView.vue` | criar | Monta a página |
| `frontend/src/features/operational/components/MyPinForm.vue` | criar | Formulário com TanStack Form e zod |
| `frontend/src/features/operational/schemas/my-pin.schema.ts` | criar | Senha obrigatória, PIN de 4 dígitos, confirmação igual |
| `frontend/src/features/operational/service.ts` | alterar | `setMyPin` |
| `frontend/src/features/operational/**/*.test.ts` | criar | Testes desta spec |

## 4. Contrato consumido

| Ação | Endpoint | Erros tratados |
|------|----------|----------------|
| Trocar PIN | `PUT /api/v1/operational/me/pin` | erro de senha do Auth 16 (campo senha); senha provisória (mensagem geral com o caminho para trocar a senha); `403 OPERATOR_NOT_ALLOWED` (mensagem geral); `422` formato |

## 5. Schemas (frontend)

- `MyPinSchema`: `password` obrigatória (até 128); `pin` exatamente 4 dígitos numéricos; `pinConfirm` igual a `pin`.

## 6. Especificação técnica

**Entrada do PIN, por dispositivo:**
- Em toque (`(pointer: coarse)`): cada campo de PIN recebe foco e o `PinPad` digita nele. Um campo por vez.
- Em desktop: o `PinInput` aceita só dígitos do teclado físico, com `inputmode="numeric"`, `autocomplete="off"` e `maxlength` 4. Nenhum teclado aparece na tela.
- Ao montar, a tela decide o modo uma vez e reage a mudanças da mídia.

**Senha:** campo `type="password"`, sem exibição. Nunca vai para o cache do vue-query (`gcTime: 0` e `reset()` após o envio, como na tela de login).

**Sucesso:** mensagem "PIN atualizado" e, quando a resposta traz `unlocked: true`, a frase "o bloqueio foi removido" (acordo, decisão 24).

**Menu:** o item "Meu PIN" em "Minha conta" aparece só para `cook`.

**Responsividade:** formulário em coluna única até 640 px; em tablet, até 640 px de largura centralizada; em desktop, coluna central com largura máxima.

## 7. Decisões desta spec

1. Teclado na tela só em toque (motivo: pedido do usuário; em desktop o teclado físico é o caminho).
2. Senha fora do cache (motivo: mesma regra da tela de login, SPEC-10 de `auth`).
3. Sem PIN atual no formulário (motivo: decisão 20).

## 8. Ajustes em outras specs

Nenhum.

## 9. Critérios de aceite

- [x] Só papel `cook` acessa a rota.
- [x] Desktop (`pointer: fine`): nenhum teclado na tela, campo de PIN aceita só dígitos do teclado físico.
- [x] Toque (`pointer: coarse`): o teclado na tela aparece e digita no campo focado.
- [x] Senha errada mostra erro no campo senha, sem limpar os PINs.
- [x] Sucesso mostra a confirmação e limpa os campos.
- [x] Senha não aparece no cache do vue-query nem no histórico do navegador.
- [x] Verificação visual em 390 × 844, 768 × 1024, 1280 × 800 e 1440 × 900, sem rolagem horizontal.
- [x] Verificação visual contra o sistema de design, não contra o HTML do preview.

## 10. Casos de teste

1. Papel `admin` é redirecionado.
2. Campo de PIN rejeita letras em desktop.
3. Em modo toque, o `PinPad` aparece e preenche o campo focado.
4. Confirmação diferente de PIN mostra erro sem chamar a API.
5. Senha errada mostra erro no campo senha, sem limpar os PINs.
6. Sucesso limpa os campos e mostra a mensagem.
7. Mensagem de bloqueio removido aparece só com `unlocked: true`.
8. Visual em 390 × 844: formulário em coluna única.

> **Revisão 4 (2026-12-02) — NAV-03:** Meu PIN muda de `/minha-conta/meu-pin` para `/configuracoes/meu-pin`, no grupo Minha Conta, só para o cozinheiro; `/minha-conta/*` redireciona para `/configuracoes/*`. No menu do avatar fica depois de "Configurações" (`accountMenu.order` 40). O cabeçalho (ícone, `<h1>` e descrição) sai da `MyPinView`; o título e a descrição vêm do `SettingsLayout`. Ver [NAV-03](../../nav/completed/SPEC-03-SETTINGS-NAV.md).
