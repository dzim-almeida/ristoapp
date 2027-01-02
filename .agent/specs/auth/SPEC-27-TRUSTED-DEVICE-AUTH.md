# Auth 27 — Aparelho confiável no login

| Campo        | Valor |
|--------------|-------|
| Status       | Backlog |
| Camada       | Backend (FastAPI) |
| Dependências | Auth 25, Auth 26 |
| Bloqueia     | — |
| Referência   | [roteiro](./ROADMAP-LOGIN-SECURITY-OWNER.md), melhoria 1 |

## 1. Objetivo

Com a Auth 25, qualquer um que saiba o e-mail de alguém consegue bloquear o login dessa pessoa errando a senha de propósito. Um aparelho que já entrou na conta passa a ter um balde próprio, e o bloqueio dos desconhecidos não o atinge.

## 2. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/modules/auth/security/trusted_device.py` | criar | cookie assinado |
| `backend/src/modules/auth/security/cookies.py` | alterar | gravar e ler o cookie |
| `backend/src/modules/auth/service.py`, `router.py` | alterar | escolher o balde; emitir o cookie |
| `backend/src/modules/auth/throttle.py`, `constants.py`, `security/throttle_keys.py` | alterar | política `LOGIN_TRUSTED` |
| `backend/src/core/config.py`, `backend/.env.example` | alterar | `TRUSTED_DEVICE_ENABLED`, `TRUSTED_DEVICE_DAYS`, `TRUSTED_DEVICE_MAX_ACCOUNTS` |
| `backend/tests/modules/auth/test_trusted_device.py` e testes de login, `tests/core/test_config.py` | criar, alterar | casos da §6 |

## 3. Especificação técnica

- **Cookie `ristoapp_trusted_device`:** JWT HS256 (`type: trusted_device`, `exp`, `iat`, `did` aleatório de 128 bits, `acc`). `HttpOnly`, path `/api/v1/auth`, `Secure`, `SameSite` e domínio iguais aos do cookie de refresh, validade de `TRUSTED_DEVICE_DAYS` (180) renovada a cada login. Não abre sessão e não traz dado pessoal.
- **`acc`:** até `TRUSTED_DEVICE_MAX_ACCOUNTS` (10) contas, `{tag: prova}`, a mais antiga sai. `tag = HMAC("trusted:account:" + user_id)` e `prova = HMAC("trusted:proof:" + user_id + ":" + password_hash)`, cortados em 128 bits. O tablet da cozinha é usado por várias pessoas; com uma conta só, cada login tiraria a confiança do anterior.
- **Confiável:** assinatura e `type` válidos, não vencido, e a prova bate com o `password_hash` atual (`compare_digest`). Trocar a senha por qualquer caminho tira a confiança de todos os aparelhos: quem entrou com a senha vazada não fica com um balde próprio.
- **Login:** confiável → política `LOGIN_TRUSTED` (5 erros em 15 min, mesmos degraus), balde por `user_id` + `did`; senão o balde da Auth 25. O acerto zera só o balde usado: o login do dono não devolve tentativas a quem o ataca.
- **Emissão:** em toda resposta que prova a posse da conta: `register`, `login` com sessão, `change-password`, `me/password` (a prova muda com a senha) e `password-reset/confirm`. Este último importa: durante um ataque, a pessoa recupera a senha e o login seguinte, no mesmo aparelho, já não passa pelo balde que o atacante enche. O `did` válido é mantido; cookie inválido vira um novo. A prova usa o hash **depois** do rehash.
- Nunca na etapa da senha provisória (não há sessão) e nunca no `refresh`. O logout não o apaga.
- **`TRUSTED_DEVICE_ENABLED: bool = True`:** desligado, o cookie não é lido nem gravado, e todo login usa o balde da Auth 25.
- **`TRUSTED_DEVICE_DAYS: int = Field(default=180, ge=1, le=365)`** e **`TRUSTED_DEVICE_MAX_ACCOUNTS: int = Field(default=10, ge=1, le=30)`**: ajustáveis pelo dono do produto sem mudar código. Reduzir vale também para o que já foi emitido: cookie com `iat` mais velho que o prazo não é confiável, e as contas a mais saem no login seguinte. O teto de 30 mantém o cookie abaixo dos 4 KB do navegador.

## 4. Decisões desta spec

1. Sem tabela de aparelhos: a prova no cookie basta e não cria dado a limpar. Por isso não há "lista de aparelhos" nem revogação individual.
2. Um cookie roubado dá ao ladrão no máximo 5 tentativas por janela, com os mesmos degraus.
3. Risco que fica: funcionário sem aparelho confiável ainda pode ser bloqueado por terceiros. A saída é o admin gerar nova senha provisória, que zera o balde.

## 5. Critérios de aceite

- [ ] Com o e-mail bloqueado por um desconhecido, o aparelho confiável entra com a senha certa.
- [ ] Cookie adulterado, vencido, de outra conta ou de antes da troca de senha conta como desconhecido, sem erro.
- [ ] O cookie nunca serve como access token, token de etapa ou refresh, nem o contrário.
- [ ] As respostas de erro do login são iguais com e sem o cookie, e nunca gravam o cookie.

## 6. Casos de teste

`test_trusted_device.py`: **01** login grava o cookie com os atributos da §3; **02** desconhecido bloqueia a conta e o confiável entra; **03** o acerto do confiável não zera o balde dos desconhecidos; **04** confiável bloqueia no quinto erro; **05** bloqueio do confiável não atinge os desconhecidos; **06** assinatura trocada, **07** vencido, **08** de outra conta, **09** texto qualquer → balde dos desconhecidos; **10** cada forma de trocar a senha derruba a confiança antiga; **11** `me/password` e `password-reset/confirm` devolvem um cookie que já vale com a senha nova; **12** duas contas no mesmo aparelho seguem confiáveis; **13** a 11ª conta tira a mais antiga; **14** senha provisória, senha errada, bloqueio e `refresh` não gravam o cookie; **15** o cookie como Bearer e como token de etapa → `401`; o access token como cookie → desconhecido; **16** desligado: não grava, não lê; **17** rehash no login: a prova vale para o hash novo; **18** cookie com 30 contas (o teto) tem menos de 4000 bytes; **20** prazo reduzido invalida o cookie antigo; **21** limite de contas reduzido; **22** limites das duas variáveis em `test_config.py` (0, 366 e 31 recusados); **19** o logout mantém o cookie.
