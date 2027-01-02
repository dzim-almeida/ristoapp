# Spec 03 — Utilitários de Segurança, Validadores e Seed

| Campo        | Valor                                                  |
|--------------|--------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 1                     |
| Camada       | Backend (FastAPI)                                      |
| Dependências | Specs 01 e 02                                          |
| Bloqueia     | Specs 04 a 08                                          |
| Referência   | RFC — Seções 2.1 (`password_hash`), 3 (Duplo Token)    |

> **Revisão 2 (2027-01-02), teto da sessão ([Auth 24](./SPEC-24-SESSION-END-AUTH.md)):** `refresh_token_expires_at(*, persistent, session_started_at)` devolve o menor entre a validade deslizante e `session_deadline(session_started_at)`.

> **Revisão 1 (2026-09-24) — decisões do usuário na implementação:** (1) `PASSWORD_MIN_LENGTH`/`MAX` vão para `src/core/validators/password.py` (a regra de backend §3.2 proíbe `core` importar de `modules`); `auth/security/password.py` os importa de lá; (2) casos 37–42 em `tests/core/validators/test_types.py` e 43–47 em `tests/scripts/test_seed.py`; (3) o `docker-compose.yml` monta `./backend/scripts:/app/scripts` (seed no container). Mensagens de exceções internas, docstrings e saída do seed em inglês (`AGENT.md` §7); só as mensagens dos validadores Pydantic (vão ao `error.details` exibido na tela) ficam em PT-BR. O seed recebe a sessão por parâmetro (testável) e usa `SelectorEventLoop` no Windows. Erros de validação do seed são impressos sem o valor digitado (`include_input=False`), para não repetir a senha. O exemplo da §10 passou de `admin@ristoapp.local` para `admin@ristoapp.com.br` (aprovado): o `NormalizedEmail` recusa domínios de uso especial (`.local`, `.test`, `localhost`).

## 1. Objetivo

Peças de segurança que os endpoints vão usar, sem expor endpoint: hash e verificação de senha; access token (JWT); refresh token (geração e hash); cookie do refresh token (gravar, ler, remover); validadores de CNPJ (inclusive alfanumérico), telefone e senha para os schemas Pydantic; seed da primeira empresa e do primeiro admin (dev).

## 2. Escopo

**Dentro:** dependências `pyjwt` e `pwdlib[argon2]`; `src/modules/auth/security/` (senha, tokens, cookie); `src/core/validators/` (CNPJ, telefone, tipos Pydantic); política de senha; `scripts/seed.py`.

**Fora:** endpoints (Specs 04–07); `get_security_context` e `require_roles` (Spec 08; aqui só a função que decodifica o token); rate limiting (§9); recuperação de senha e confirmação de e-mail (pós-MVP).

## 3. Dependências novas

`uv add pyjwt "pwdlib[argon2]"`. `pyjwt`: access token (a lib da documentação do FastAPI; sem dependências extras para HS256). `pwdlib[argon2]`: Argon2id, substituto do `passlib` (sem manutenção). **Argon2id, não Bcrypt:** o Bcrypt ignora tudo após 72 bytes (exigiria limite extra) e o Argon2id é o recomendado pela OWASP.

## 4. Arquivos afetados

| Arquivo | Ação |
|---------|------|
| `docker-compose.yml` | alterar (volume de `scripts/`, R1) |
| `backend/pyproject.toml` | alterar (`pyjwt`, `pwdlib[argon2]`) |
| `backend/scripts/__init__.py` (vazio), `scripts/seed.py` | criar |
| `backend/src/core/validators/__init__.py` (reexporta os tipos), `cnpj.py`, `password.py` (limites de senha, R1), `phone.py`, `types.py` | criar |
| `backend/src/modules/auth/security/__init__.py`, `password.py`, `tokens.py`, `cookies.py` | criar |
| `backend/tests/core/validators/test_cnpj.py`, `test_phone.py`, `test_types.py` (casos 37–42, R1) | criar |
| `backend/tests/scripts/test_seed.py` (casos 43–47, R1) | criar |
| `backend/tests/modules/auth/test_security.py` | criar |

Validadores ficam em `core` (CNPJ e telefone aparecem em outros módulos, ex.: fornecedores no `inventory`); senha, JWT e cookie ficam em `modules/auth/security`.

## 5. Senha — `src/modules/auth/security/password.py`

`_hasher = PasswordHash.recommended()` (Argon2id). Funções públicas async, rodando em `run_in_threadpool`:
- `hash_password(password) -> str`;
- `verify_password(password, password_hash) -> tuple[bool, str | None]`: `(confere, novo_hash)`; `novo_hash` vem preenchido quando os parâmetros do Argon2 mudaram (rehash transparente, gravado pelo login, Spec 05);
- `verify_dummy_password(password) -> None`: verifica contra um hash fixo (`_dummy_hash`, `lru_cache`) para gastar o mesmo tempo de uma verificação real quando o e-mail não existe.

**Regras:** hash **fora do event loop** (Argon2 é lento, dezenas a centenas de ms; direto numa rota `async` travaria o servidor); **proteção contra enumeração por tempo** (sem o dummy, e-mail inexistente responderia em ~5 ms e existente em ~100 ms).

### 5.1. Política de senha

| Regra | Valor | Motivo |
|-------|-------|--------|
| Tamanho mínimo | 8 caracteres | Tela de cadastro ("Mínimo de 8 caracteres") |
| Tamanho máximo | 128 caracteres | Evita senhas gigantes sobrecarregando o Argon2 |
| Não pode ser só espaços | — | Evita senha vazia disfarçada |
| Composição (maiúscula, número, símbolo) | **Não exigida** | NIST SP 800-63B: comprimento protege mais que composição |

O medidor de força (4 barras) é só orientação visual no frontend (Spec 11). A senha **não** passa por `strip()`: espaços nas pontas fazem parte dela.

## 6. Tokens — `src/modules/auth/security/tokens.py`

- `settings = get_settings()`; `ACCESS_TOKEN_TYPE = "access"`; `REQUIRED_CLAIMS = ["sub","cid","role","name","type","iat","exp"]`.
- `TokenError(Exception)`: token ausente, malformado, expirado, assinatura inválida ou tipo errado.
- `AccessTokenClaims` (`dataclass(frozen=True, slots=True)`): `user_id: UUID`, `company_id: UUID`, `role: CompanyRole`, `name: str`.
- `create_access_token(*, user_id, company_id, role, name) -> str`: payload `sub` (user_id), `cid` (company_id), `role` (valor), `name`, `type="access"`, `iat` (agora UTC), `exp` (agora + `ACCESS_TOKEN_EXPIRE_MINUTES`); `jwt.encode(..., SECRET_KEY, algorithm=JWT_ALGORITHM)`.
- `decode_access_token(token) -> AccessTokenClaims`: `jwt.decode` com `algorithms=[JWT_ALGORITHM]`, `options={"require": REQUIRED_CLAIMS}`, `leeway=10`; `jwt.InvalidTokenError` → `TokenError`; `type != "access"` → `TokenError`; UUID inválido ou `role` fora do enum → `TokenError`.
- `generate_refresh_token() -> (raw, sha256_hex)`: `secrets.token_urlsafe(48)`; só o hash vai para o banco. `hash_refresh_token(raw)` = SHA-256 hex (64 caracteres, cabe no `VARCHAR(255)`). `refresh_token_expires_at(*, persistent)` = agora UTC + `REFRESH_TOKEN_REMEMBER_DAYS` (persistente) ou `REFRESH_TOKEN_EXPIRE_DAYS`.

**Regras:**
- `algorithms=[...]` sempre explícito no `decode` (evita *algorithm confusion*).
- Todas as claims são obrigatórias: token sem `cid` ou `role` é rejeitado na decodificação, não com `KeyError` na rota.
- `type` é verificado: só token de acesso vale no header `Authorization`.
- `leeway=10` s tolera diferença de relógio entre servidores.
- `role` inválido gera `TokenError`: papel removido do enum futuramente invalida tokens antigos.
- Refresh token **não é JWT**: valor aleatório de 384 bits (64 caracteres), sem informação; usuário, empresa, validade e revogação estão no banco.
- SHA-256 simples, sem sal, basta para o refresh token (valor aleatório e longo; sem tabela pré-calculada possível), diferente da senha.
- O `name` vai no JWT (RFC). O JWT é só assinado, não criptografado: aceitável porque o token fica só na memória do frontend. **Nenhum outro dado pessoal** (e-mail, telefone, CNPJ) entra no token.

## 7. Cookie — `src/modules/auth/security/cookies.py`

- `set_refresh_cookie(response, raw_token, *, persistent, expires_at)`: usa `settings.refresh_cookie_params` (`key`, `path`, `domain`, `secure`, `httponly`, `samesite`); com `persistent=True` define `max_age` (segundos até `expires_at`) e `expires`; com `False` o cookie é **de sessão** (sem `Max-Age` nem `Expires`).
- `clear_refresh_cookie(response)`: `delete_cookie` com os **mesmos** `key`, `path`, `domain`, `secure`, `httponly`, `samesite` da gravação (qualquer diferença = outro cookie para o navegador, e o original não é apagado).
- `read_refresh_cookie(request) -> str | None`: `request.cookies.get(REFRESH_COOKIE_NAME) or None`.

| Opção na tela | Cookie | `expires_at` no banco |
|---------------|--------|-----------------------|
| "Lembrar de mim" marcada (`persistent=True`) | Persistente, com `Max-Age` | `REFRESH_TOKEN_REMEMBER_DAYS` (30 dias) |
| Desmarcada (`persistent=False`) | **De sessão**, sem `Max-Age` nem `Expires` | `REFRESH_TOKEN_EXPIRE_DAYS` (7 dias) |

Cookie de sessão é apagado ao fechar o navegador; o `expires_at` no banco continua sendo o limite real (alguns navegadores restauram cookies de sessão ao reabrir).

## 8. Validadores — `src/core/validators/`

### 8.1. CNPJ — `cnpj.py`

Numérico e **alfanumérico** (IN RFB nº 2.229/2024, desde julho de 2026).
- `normalize_cnpj(value)`: remove `[.\-/\s]` e põe em maiúsculas. Formato válido: `^[0-9A-Z]{12}[0-9]{2}$`.
- `is_valid_cnpj(value)` (espera valor normalizado): recusa formato inválido e todos os caracteres iguais (`00000000000000`...); confere os dois DVs.
- **DV:** cada um dos 12 primeiros caracteres vira número por `ord(c) − 48` (`'0'`→0, `'9'`→9, `'A'`→17, `'Z'`→42; idêntico ao cálculo antigo para só numéricos). 1º DV: soma com pesos `5,4,3,2,9,8,7,6,5,4,3,2`; resto da divisão por 11: `< 2` → 0, senão `11 − resto`. 2º DV: mesma conta sobre os 12 caracteres + 1º DV, pesos `6,5,4,3,2,9,8,7,6,5,4,3,2`.
- `format_cnpj(value)`: `12ABC34501DE35` → `12.ABC.345/01DE-35` (exibição).
- Conferido com o exemplo oficial da Receita (`12.ABC.345/01DE-35`) e com CNPJs numéricos conhecidos (`11.222.333/0001-81`).

### 8.2. Telefone — `phone.py`

Brasil, só dígitos: DDD (2) + número (8 ou 9).
- `normalize_phone(value)`: mantém só dígitos; com 12 ou 13 dígitos começando em `55`, remove o `55`.
- `is_valid_phone(value)` (espera valor normalizado): 10 ou 11 dígitos; DDD sem o dígito `0`; número de 9 dígitos começa com `9` (celular); número de 8 dígitos começa com `2`, `3`, `4` ou `5` (fixo).
- A regra do DDD é checagem de formato, não lista oficial da Anatel (barra erros de digitação comuns).

### 8.3. Tipos Pydantic — `types.py`

Normalizam e validam em um passo, para os schemas das Specs 04 e 05:
- `CNPJ`: `normalize_cnpj` + `is_valid_cnpj`; erro `"CNPJ inválido."`.
- `BRPhone`: `normalize_phone` + `is_valid_phone`; erro `"Telefone inválido. Informe DDD e número."`.
- `Password`: `StringConstraints(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)` + não só espaços (`"A senha não pode ser composta só de espaços."`).
- `NormalizedEmail`: `EmailStr` + `strip().lower()` (casa com `CHECK (email = lower(email))` da Spec 02). `EmailStr` usa `email-validator`, já no `fastapi[standard]`.
- `PersonName`: strip, 3–150. `TradeName`: strip, 2–150 (tamanhos das colunas `VARCHAR(150)`).
- Os limites de senha vêm de `core/validators/password.py` (R1; a versão original os importava de `modules/auth`).

## 9. Rate limiting (registro, não implementação)

Fora desta spec; registro para spec futura: limite por IP e por e-mail no `/auth/login` (ex.: 5 tentativas/min); limite por IP no `/auth/register`; no Render o IP real vem no header `X-Forwarded-For` (ler da conexão devolveria o IP do proxy e todos dividiriam o limite).

## 10. Seed — `scripts/seed.py`

Cria uma empresa, um usuário e o vínculo `admin`: login funcionando no ambiente local antes da tela de cadastro e populador de bancos de teste.

Uso: `docker compose exec backend uv run python -m scripts.seed --name "Carlos Almeida" --email admin@ristoapp.com.br --company "RistoApp Matriz" --cnpj 11.222.333/0001-81` (a senha é pedida no terminal, sem eco).

| Parâmetro | Obrig. | Descrição |
|-----------|--------|-----------|
| `--name` | Sim | Nome do admin |
| `--email` | Sim | E-mail do admin |
| `--company` | Sim | Nome fantasia |
| `--cnpj` | Não | Com ou sem pontuação |
| `--password` | Não | Se omitido, `getpass`; evitar na linha de comando (histórico do terminal) |

**Comportamento:**
1. **Bloqueado em produção** (`ENVIRONMENT=production` encerra com erro; lá o primeiro admin vem da tela de cadastro, Spec 04).
2. Valida com os tipos da §8.3 (`SeedInput`: `PersonName`, `NormalizedEmail`, `Password`, `TradeName`, `CNPJ | None`), para nunca gravar o que a API recusaria.
3. **Idempotente:** e-mail existente → informa e encerra sem erro, sem criar nada.
4. Empresa, usuário e vínculo na **mesma transação** (`session.begin()`; `flush` entre usuário/empresa e vínculo); falha = nada gravado.
5. `terms_accepted_at` e `terms_version` ficam nulos (aceite pertence ao cadastro real).
6. Imprime só e-mail e nome da empresa. **Nunca a senha nem o hash.**

## 11. Critérios de aceite

- [x] `pyjwt` e `pwdlib[argon2]` adicionados ao `pyproject.toml` via `uv add`.
- [x] `hash_password` gera hashes Argon2id (prefixo `$argon2id$`) e dois hashes da mesma senha são diferentes.
- [x] `hash_password`, `verify_password` e `verify_dummy_password` não bloqueiam o event loop.
- [x] `create_access_token` gera um JWT com exatamente as claims da RFC (`sub`, `cid`, `role`, `name`, `type`, `iat`, `exp`).
- [x] `decode_access_token` lança `TokenError` para token expirado, assinatura inválida, algoritmo diferente, claim faltando, `type` diferente de `access`, UUID inválido ou papel desconhecido.
- [x] `generate_refresh_token` gera valores diferentes a cada chamada, e o hash tem 64 caracteres hexadecimais.
- [x] O cookie gravado tem `HttpOnly`, `Path` e `SameSite` conforme o `.env`, e só tem `Max-Age` quando `persistent=True`.
- [x] `clear_refresh_cookie` remove de fato o cookie gravado por `set_refresh_cookie`.
- [x] Os validadores aceitam CNPJ numérico e alfanumérico válidos e recusam DV errado, repetições e formatos inválidos.
- [x] O seed cria empresa, usuário e vínculo, é idempotente e se recusa a rodar em produção.
- [x] Nenhum log, mensagem de erro ou saída do seed contém senha, hash, refresh token em texto ou o JWT completo.

## 12. Casos de teste

### Senha — `tests/modules/auth/test_security.py`

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 01 | `hash_password("senha-segura")` | Começa com `$argon2id$` |
| 02 | Dois hashes da mesma senha | Diferentes (sal aleatório) |
| 03 | `verify_password` com senha correta | `(True, None)` |
| 04 | `verify_password` com senha errada | `(False, None)` |
| 05 | `verify_dummy_password` | Não lança erro e retorna `None` |

### Access token

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 06 | Criar e decodificar | `AccessTokenClaims` com os mesmos valores |
| 07 | Token expirado (gerado com `exp` no passado) | `TokenError` |
| 08 | Token assinado com outra chave | `TokenError` |
| 09 | Token com `alg: none` | `TokenError` |
| 10 | Token sem a claim `cid` | `TokenError` |
| 11 | Token com `type: refresh` | `TokenError` |
| 12 | Token com `role: manager` | `TokenError` |
| 13 | Token com `sub` que não é UUID | `TokenError` |
| 14 | String qualquer (`"abc"`) | `TokenError` |

### Refresh token e cookie

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 15 | `generate_refresh_token()` duas vezes | Tokens e hashes diferentes |
| 16 | `hash_refresh_token(raw)` do token gerado | Igual ao hash retornado junto |
| 17 | `refresh_token_expires_at(persistent=True)` | Agora + 30 dias (com o `.env` padrão) |
| 18 | `refresh_token_expires_at(persistent=False)` | Agora + 7 dias |
| 19 | `set_refresh_cookie(..., persistent=True)` | `Set-Cookie` com `Max-Age`, `HttpOnly`, `Path=/api/v1/auth` |
| 20 | `set_refresh_cookie(..., persistent=False)` | `Set-Cookie` **sem** `Max-Age` e sem `Expires` |
| 21 | `clear_refresh_cookie` | `Set-Cookie` com `Max-Age=0` e o mesmo `Path` |
| 22 | `read_refresh_cookie` sem cookie | `None` |

### CNPJ — `tests/core/validators/test_cnpj.py`

| #  | Entrada | Resultado esperado |
|----|---------|--------------------|
| 23 | `11.222.333/0001-81` | Válido, normalizado para `11222333000181` |
| 24 | `12.ABC.345/01DE-35` | Válido, normalizado para `12ABC34501DE35` |
| 25 | `12.abc.345/01de-35` (minúsculas) | Válido, normalizado para `12ABC34501DE35` |
| 26 | `11.222.333/0001-82` (DV errado) | Inválido |
| 27 | `00.000.000/0000-00` | Inválido |
| 28 | `12ABC34501DEAB` (letra no DV) | Inválido |
| 29 | `1122233300018` (13 caracteres) | Inválido |
| 30 | `format_cnpj("12ABC34501DE35")` | `12.ABC.345/01DE-35` |

### Telefone — `tests/core/validators/test_phone.py`

| #  | Entrada | Resultado esperado |
|----|---------|--------------------|
| 31 | `(11) 98765-4321` | Válido, normalizado para `11987654321` |
| 32 | `(85) 3412-5678` (fixo) | Válido, normalizado para `8534125678` |
| 33 | `+55 85 98765-4321` | Válido, normalizado para `85987654321` |
| 34 | `(11) 88765-4321` (9 dígitos sem começar com 9) | Inválido |
| 35 | `(01) 98765-4321` (DDD com zero) | Inválido |
| 36 | `98765-4321` (sem DDD) | Inválido |

### Tipos Pydantic

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 37 | `NormalizedEmail` com `" Carlos@X.com "` | `carlos@x.com` |
| 38 | `Password` com 7 caracteres | Erro de validação |
| 39 | `Password` com 129 caracteres | Erro de validação |
| 40 | `Password` com 8 espaços | Erro de validação |
| 41 | `Password` com `"  senha com espaços  "` | Aceita, sem remover os espaços |
| 42 | `PersonName` com `"  Carlos  "` | `Carlos` |

### Seed

| #  | Cenário | Resultado esperado |
|----|---------|--------------------|
| 43 | Banco vazio, dados válidos | Empresa, usuário e vínculo `admin` criados |
| 44 | Rodar de novo com o mesmo e-mail | Nada criado, sem erro |
| 45 | `ENVIRONMENT=production` | Encerra com erro, nada criado |
| 46 | CNPJ inválido | Erro de validação, nada criado |
| 47 | Após o seed, `verify_password` com a senha informada | `(True, None)` |
