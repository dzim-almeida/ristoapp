# Roteiro — segurança do login e proteção do dono (Lote 1)

_Criado em 2027-01-02. Branch: `feat/auth-security-login-owner` (até a Team 06, `feat/auth-seguranca-login-dono`), a partir de `develop`. Um commit por spec; sem PR nesta série (decisão da coordenação geral)._

Faixas reservadas: Auth 22 a 30 e Team 06 e 07 são deste lote (a Auth 30 ficou livre). O Lote 2 usa CORE-06, Auth 31 a 36 e Team 08 e 09.

## 1. Passos

| # | Spec | Camada | Migração | Depende de |
|---|------|--------|----------|------------|
| 1 | [Auth 22](./completed/SPEC-22-OWNER-MARKER-AUTH.md) — marcador de dono | Backend | sim | — |
| 2 | [Team 06](../team/completed/SPEC-06-OWNER-RULES-TEAM.md) — regras do dono | Backend | — | 1 |
| 3 | [Team 07](../team/completed/SPEC-07-FRONT-OWNER-TEAM.md) — tela de equipe | Frontend | — | 2 |
| 4 | [Auth 23](./completed/SPEC-23-LOG-EXTRA-AUTH.md) — campos nos logs | Backend | — | — |
| 5 | [Auth 24](./completed/SPEC-24-SESSION-END-AUTH.md) — fim das sessões | Backend | sim | 1 |
| 6 | [Auth 25](./completed/SPEC-25-LOGIN-THROTTLE-AUTH.md) — limite no login | Backend | sim | 4, 5 |
| 7 | [Auth 26](./SPEC-26-REAUTH-THROTTLE-AUTH.md) — limite na reautenticação | Backend | — | 6 |
| 8 | [Auth 27](./SPEC-27-TRUSTED-DEVICE-AUTH.md) — aparelho confiável | Backend | — | 7 |
| 9 | [Auth 28](./SPEC-28-PASSWORD-RESET-LIMITS-AUTH.md) — limites da recuperação | Backend | — | 6 |
| 10 | [Auth 29](./SPEC-29-FRONT-BLOCKED-AUTH.md) — telas de bloqueio | Frontend | — | 7 |

**Integração:** a Auth 22 e a Team 06 só entram juntas num merge ou deploy. Sem a Team 06, rebaixar ou desativar o dono esbarra no CHECK do banco e responde `500`.

**Ordem de deploy:** a Auth 25 não vai para produção sozinha. Ela sobe junto com a Auth 27 (aparelho confiável) e a Auth 29 (tela de bloqueio). Sem elas, quem sabe o e-mail de alguém bloqueia o login dessa pessoa por até 60 min de cada vez, sem saída para o aparelho dela. O caminho recomendado é publicar o lote inteiro de uma vez, com as migrações até `83eba6c1fd4e` antes do código.

**Nomes:** identificadores, arquivos de código, testes, logs, migrações, branch e commits em inglês; docs e texto da tela em PT-BR (`AGENT.md` §7). Arquivos de spec e ADR com slug em inglês.

Uma sessão por spec, uma por vez; a coordenadora revisa cada entrega antes da próxima.

## 2. Origem

- **Melhoria 2 (crítica), admin alterando o dono:** passos 1 a 3. Decisão em [ADR-002](../../docs/team/adr/ADR-002-RESTAURANT-OWNER.md); dados de produção no [runbook](../../docs/team/RUNBOOK-OWNER.md).
- **Melhoria 1, limite no login:** passos 6, 7, 8 e 10.
- **Correções menores (lista fechada em cinco):** (a) logs sem `extra` → 4; (b) token revogado derruba sessões novas → 5; (c) conexão presa no Argon2 → 6; (d) código de recuperação cancelado por terceiros → 9; (e) teto absoluto da sessão → 5.

## 3. Decisões confirmadas pelo dono do produto

_Confirmação informada pela coordenação geral em 2027-01-02. Vale para as sete._

1. Admin não gerencia outro admin, nem para cadastrar, promover ou alterar: só o dono. Admin também não age sobre o dono, nem edita nome nem telefone dele.
2. Um dono por empresa; transferência de propriedade fora.
3. Empresa sem dono depois do backfill: ninguém cadastra, promove nem altera admin nela até o runbook.
4. Login: 10 erros em 15 min no aparelho desconhecido e 5 no confiável; reautenticação: 5 em 15 min por usuário; bloqueios de 1, 5, 15 e 60 min.
5. Aparelho confiável ligado por padrão (`TRUSTED_DEVICE_ENABLED`), 180 dias (`TRUSTED_DEVICE_DAYS`), até 10 contas (`TRUSTED_DEVICE_MAX_ACCOUNTS`), tudo ajustável por variável de ambiente, sem efeito depois da troca de senha.
6. Recuperação: 10 pedidos por hora por IP e 60 códigos por hora no total.
7. Teto de 90 dias por sessão (`SESSION_ABSOLUTE_DAYS`).

## 4. Fora do lote (registrado)

- Limite por IP no login: segunda fase, depois de o `X-Forwarded-For` ser confiável.
- Corrida do PIN (`operational/services/pins.py`): a conferência do bloqueio e a contagem não são atômicas, então uma rajada passa de 5 tentativas. Exige o cookie de um aparelho pareado e é limitada pelo pool de conexões (cerca de 15 por bloqueio). Não é grave; fica como pendência do `operational`.

- **`logout` que cruza um `refresh` do mesmo token:** responde `204`, mas o token novo da rotação segue aberto até vencer. Exige os dois pedidos no mesmo instante, no mesmo aparelho. Anterior ao lote; fica como pendência do `auth`.
- **Sessões encerradas antes do deploy** seguem só revogadas até vencer (no máximo 30 dias), e um aparelho antigo delas ainda pode ser lido como roubo.
- **Eventos `info`** de `recipes`, `sales`, `purchasing`, `production`, `stock_count` e `operational` não chegam a nenhum log: esses módulos não têm logger configurado. Anterior ao lote.

- **Contador do PIN no mesmo pool do pedido** (`operational/dependencies.py`): abre a segunda conexão no pool principal, com o mesmo risco de parar a API medido na Auth 26 (§4.1). Simulação com o pool da API (5 + 10 = 15 conexões), em que cada pedido segura uma conexão e pede outra: 10 pedidos simultâneos, nenhuma falha; 20 pedidos, 17 falhas por falta de conexão (em produção, 30 s de espera antes do erro). É uma simulação do padrão, não um teste da rota do PIN. Correção proposta: `get_counter_session` usar `SideSessionLocal` (criada na Auth 26), com um teste. Anterior ao lote e de outro módulo: a coordenação geral deixou fora deste lote e leva a decisão ao dono do produto.

## 5. Verificação final

Uma vez, depois da última mudança de código: suíte completa do backend (`TEST_DB=local`), `npm run test`, `npm run lint`, `npx vue-tsc --noEmit -p tsconfig.app.json`, um head no Alembic e `check_harness.py`. `alembic downgrade` não é executado sem autorização. Nenhum critério pede navegador.
