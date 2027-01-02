# Auth 28 — Limites da recuperação de senha

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 19, Auth 25 |
| Bloqueia     | — |
| Referência   | [roteiro](./ROADMAP-LOGIN-SECURITY-OWNER.md), correção (d) |

## 1. Objetivo

Hoje, pedir um código para o e-mail de outra pessoa cancela o código que ela acabou de receber (`revoke_open_reset_codes` em `request_password_reset`). Além disso, nada limita o total de e-mails enviados. Um pedido novo deixa de cancelar o código válido, e passam a existir limites por IP e geral.

## 2. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/service.py` | alterar | `request_password_reset`, `verify_password_reset` |
| `backend/src/modules/auth/database/repository.py` | alterar | `list_open_reset_codes_for_update` no lugar de `get_open_reset_code_for_update` |
| `backend/src/modules/auth/router.py` | alterar | passa o IP |
| `backend/src/modules/auth/throttle.py`, `constants.py`, `security/throttle_keys.py` | alterar | políticas `RESET_IP` e `RESET_GLOBAL` |
| `backend/tests/modules/auth/test_password_reset.py` | alterar | casos da §6 |

Sem migração e sem mudança de contrato: as respostas são as de hoje.

## 3. Especificação técnica

- **Pedido**, na ordem: (1) balde do IP, para todo pedido, exista ou não o e-mail; (2) conta elegível; (3) até 3 códigos por hora por conta, como hoje; (4) balde geral, só quando um código vai ser emitido; (5) grava o código novo **sem revogar** os abertos. Qualquer recusa → `None`: a mesma resposta `200`.
- **Políticas:** `RESET_IP` 10 por hora e `RESET_GLOBAL` 60 por hora, com um bloqueio fixo de 1 hora. São contadores de pedidos: não há `release`. Sem IP conhecido, pula o passo 1. O bloqueio geral registra `password_reset_global_limit` em `warning`; o do IP, `password_reset_ip_limited` em `info`.
- **Conferência:** trava todos os códigos abertos da conta (`ORDER BY created_at, id`) e compara com cada um, sem parar no primeiro. Bateu → só aquele recebe `verified_at`. Não bateu → soma 1 erro em **todos** e revoga os que chegaram a 5. Assim o total de palpites que o atacante ganha é o mesmo de hoje: 5 por código, 3 códigos por hora.
- A confirmação continua revogando os outros códigos e encerrando as sessões.

## 4. Decisões desta spec

1. O IP vem do primeiro valor do `X-Forwarded-For` (`get_client_ip`), que quem chama a API direto pode forjar. O limite por IP só encarece o abuso comum; o geral é o que protege a cota de e-mail. Rever na segunda fase, com o proxy confiável.
2. Risco que fica: quem gasta os 3 códigos por hora de uma conta impede novos pedidos até a hora virar. Os códigos dessa hora chegam à caixa da própria pessoa e valem 15 minutos cada. O link por e-mail do Lote 2 deve tratar isso.
3. Risco que fica: 5 erros de um terceiro ainda invalidam os códigos abertos. Sem isso, 6 dígitos seriam adivinháveis.

## 5. Critérios de aceite

- [ ] Um segundo pedido não invalida o primeiro código: os dois funcionam dentro do prazo.
- [ ] Nenhum código aceita mais de 5 palpites.
- [ ] A resposta do pedido é idêntica nas recusas por IP, por conta, no limite geral e para e-mail desconhecido.

## 6. Casos de teste

`test_password_reset.py`: **01** dois pedidos: o primeiro código confirma; **02** dois pedidos: o segundo confirma; **03** pedido novo não cancela um código já conferido, e a etapa termina; **04** erro soma nos dois códigos; **05** código com 4 erros e outro novo: o erro seguinte revoga só o primeiro; **06** confirmar revoga os outros; **07** quarto pedido da hora na conta: sem código; **08** 11º pedido do mesmo IP, com e-mails diferentes e inexistentes: sem código e mesma resposta; **09** outro IP não é afetado; **10** sem IP, não há limite por IP; **11** limite geral atingido: sem código, mesma resposta, log `warning`; **12** pedido para e-mail desconhecido não gasta o limite geral; **13** logs sem IP em claro no banco, sem e-mail e sem código.
Os casos da Auth 19 que esperavam o cancelamento do código anterior passam a esperar que ele continue válido.
