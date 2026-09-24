# Spec 03 — Utilitários de Segurança, Validadores e Seed

| Campo        | Valor                                                  |
|--------------|--------------------------------------------------------|
| Status       | Concluída (2026-09-24) — revisão 1                     |
| Camada       | Backend (FastAPI)                                      |
| Dependências | Specs 01 e 02                                          |
| Bloqueia     | Specs 04 a 08                                          |
| Referência   | RFC — Seções 2.1 (`password_hash`), 3 (Duplo Token)    |

> **Revisão 1 (2026-09-24) — decisões do usuário na implementação:** (1) os limites de senha (`PASSWORD_MIN_LENGTH`/`MAX`) vão para `src/core/validators/password.py`, porque a regra de backend §3.2 proíbe `core` importar de `modules`; o `auth/security/password.py` passa a importá-los de lá; (2) os casos 37–42 ficam em `tests/core/validators/test_types.py` e os casos 43–47 em `tests/scripts/test_seed.py`; (3) o `docker-compose.yml` monta `./backend/scripts:/app/scripts`, para o seed rodar no container. Além disso, as mensagens de exceções internas, as docstrings e a saída do seed ficam em inglês (`AGENT.md` §7). Só as mensagens dos validadores Pydantic (vão para o `error.details` exibido na tela) ficam em PT-BR. O seed recebe a sessão por parâmetro (testável com a sessão de teste) e usa `SelectorEventLoop` no Windows. Erros de validação do seed são impressos sem o valor digitado (`include_input=False`), porque a mensagem padrão do Pydantic repetiria a senha. **Pendente de confirmação do usuário:** o exemplo `admin@ristoapp.local` da §10 é recusado pelo `NormalizedEmail` (o `email-validator` rejeita domínios de uso especial como `.local`, `.test` e `localhost`); os testes e a docstring do seed usam `admin@ristoapp.com.br`.

---

## 1. Objetivo

Criar as peças de segurança que os endpoints vão usar, sem expor nenhum endpoint ainda:

- hash e verificação de senha;
- emissão e validação do access token (JWT);
- geração e hash do refresh token;
- gravação, leitura e remoção do cookie do refresh token;
- validadores de CNPJ (incluindo o alfanumérico), telefone e senha, prontos para uso nos schemas Pydantic;
- script de seed com a primeira empresa e o primeiro admin, para desenvolvimento.

Ao final desta spec, tudo pode ser testado por testes unitários, e o seed permite ter um usuário no banco para as specs de login.

## 2. Escopo

**Dentro do escopo**
- Dependências `pyjwt` e `pwdlib[argon2]`.
- Módulo `src/modules/auth/security/` (senha, tokens, cookie).
- Módulo `src/core/validators/` (CNPJ, telefone, tipos Pydantic).
- Política de senha.
- Script `scripts/seed.py`.

**Fora do escopo**
- Endpoints (Specs 04 a 07).
- Dependências `get_security_context` e `require_roles` (Spec 08). Esta spec só entrega a função que decodifica o token.
- Rate limiting de login e cadastro (tarefa futura, ver seção 9).
- Recuperação de senha e confirmação de e-mail (pós-MVP).

---

## 3. Dependências novas

```bash
uv add pyjwt "pwdlib[argon2]"
```

| Pacote            | Uso | Motivo da escolha |
|-------------------|-----|-------------------|
| `pyjwt`           | Emitir e validar o access token | Biblioteca que a documentação atual do FastAPI usa. Mantida e sem dependências extras para HS256 |
| `pwdlib[argon2]`  | Hash de senha com Argon2id | Substituto do `passlib`, que não é mais mantido e quebra em versões novas do Python. Também é o que a documentação do FastAPI recomenda hoje |

**Argon2id, e não Bcrypt:** a RFC aceita os dois. O Bcrypt ignora tudo depois de 72 bytes da senha, o que exigiria um limite a mais na validação. O Argon2id não tem essa limitação e é o algoritmo recomendado pela OWASP.

---

## 4. Arquivos afetados

```
docker-compose.yml                         # ALTERAR — volume de scripts/ (Revisão 1)
backend/
├── pyproject.toml                         # ALTERAR — pyjwt, pwdlib[argon2]
├── scripts/
│   ├── __init__.py                        # CRIAR (vazio)
│   └── seed.py                            # CRIAR
├── src/
│   ├── core/
│   │   └── validators/
│   │       ├── __init__.py                # CRIAR — reexporta os tipos
│   │       ├── cnpj.py                    # CRIAR
│   │       ├── password.py                # CRIAR — limites de senha (Revisão 1)
│   │       ├── phone.py                   # CRIAR
│   │       └── types.py                   # CRIAR — tipos Annotated do Pydantic
│   └── modules/
│       └── auth/
│           └── security/
│               ├── __init__.py            # CRIAR
│               ├── password.py            # CRIAR
│               ├── tokens.py              # CRIAR
│               └── cookies.py             # CRIAR
└── tests/
    ├── core/validators/
    │   ├── test_cnpj.py                   # CRIAR
    │   ├── test_phone.py                  # CRIAR
    │   └── test_types.py                  # CRIAR — casos 37–42 (Revisão 1)
    ├── scripts/
    │   └── test_seed.py                   # CRIAR — casos 43–47 (Revisão 1)
    └── modules/auth/
        └── test_security.py               # CRIAR
```

**Por que os validadores ficam em `core` e não em `auth`:** CNPJ e telefone vão aparecer em outros módulos (fornecedores no `inventory`, por exemplo). Senha, JWT e cookie só interessam à autenticação, por isso ficam em `modules/auth/security`.

---

## 5. Senha — `src/modules/auth/security/password.py`

```python
from functools import lru_cache

from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash

_hasher = PasswordHash.recommended()  # Argon2id com parâmetros recomendados

PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


def _hash(password: str) -> str:
    return _hasher.hash(password)


def _verify_and_update(password: str, password_hash: str) -> tuple[bool, str | None]:
    return _hasher.verify_and_update(password, password_hash)


@lru_cache
def _dummy_hash() -> str:
    return _hash("ristoapp-dummy-password-for-timing")


async def hash_password(password: str) -> str:
    return await run_in_threadpool(_hash, password)


async def verify_password(password: str, password_hash: str) -> tuple[bool, str | None]:
    """
    Retorna (senha_confere, novo_hash).
    novo_hash vem preenchido quando os parâmetros do Argon2 mudaram e o hash
    antigo deve ser substituído no banco (rehash transparente no login).
    """
    return await run_in_threadpool(_verify_and_update, password, password_hash)


async def verify_dummy_password(password: str) -> None:
    """
    Gasta o mesmo tempo de uma verificação real. Usado no login quando o e-mail
    não existe, para que o tempo de resposta não revele quais e-mails estão cadastrados.
    """
    await run_in_threadpool(_verify_and_update, password, _dummy_hash())
```

**Regras:**
- **Hash fora do event loop.** O Argon2 é propositalmente lento (dezenas a centenas de milissegundos) e bloqueia a thread. Chamado direto numa rota `async`, ele trava todas as outras requisições do servidor enquanto calcula. Por isso as funções públicas usam `run_in_threadpool`.
- **Rehash transparente.** Se o `pwdlib` mudar os parâmetros recomendados no futuro, `verify_password` devolve um hash novo. O login (Spec 05) grava esse hash no lugar do antigo.
- **Proteção contra enumeração por tempo.** Sem o `verify_dummy_password`, um login com e-mail inexistente responderia em 5 ms e um com e-mail existente em 100 ms. Pela diferença, um atacante descobriria quais e-mails têm conta.

### 5.1. Política de senha

| Regra | Valor | Motivo |
|-------|-------|--------|
| Tamanho mínimo | 8 caracteres | Indicado na tela de cadastro ("Mínimo de 8 caracteres") |
| Tamanho máximo | 128 caracteres | Evita que senhas gigantes sejam usadas para sobrecarregar o servidor, já que o Argon2 é caro |
| Não pode ser só espaços | — | Evita senha vazia disfarçada |
| Composição (maiúscula, número, símbolo) | **Não exigida** | Segue a recomendação do NIST (SP 800-63B): comprimento protege mais do que regras de composição, que levam a senhas previsíveis como `Senha@123` |

O medidor de força da tela de cadastro (4 barras) é só orientação visual no frontend (Spec 11). O backend aplica apenas as regras da tabela.

A senha **não** passa por `strip()`: espaços no começo ou no fim fazem parte dela.

---

## 6. Tokens — `src/modules/auth/security/tokens.py`

```python
import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt

from src.core.config import get_settings
from src.modules.auth.database.model import CompanyRole

settings = get_settings()

ACCESS_TOKEN_TYPE = "access"
REQUIRED_CLAIMS = ["sub", "cid", "role", "name", "type", "iat", "exp"]


class TokenError(Exception):
    """Token ausente, malformado, expirado, com assinatura inválida ou de tipo errado."""


@dataclass(frozen=True, slots=True)
class AccessTokenClaims:
    user_id: uuid.UUID
    company_id: uuid.UUID
    role: CompanyRole
    name: str


# ---------------------------------------------------------------------------
# Access token (JWT)
# ---------------------------------------------------------------------------

def create_access_token(
    *, user_id: uuid.UUID, company_id: uuid.UUID, role: CompanyRole, name: str
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "cid": str(company_id),
        "role": role.value,
        "name": name,
        "type": ACCESS_TOKEN_TYPE,
        "iat": now,
        "exp": now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> AccessTokenClaims:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": REQUIRED_CLAIMS},
            leeway=10,
        )
    except jwt.InvalidTokenError as exc:
        raise TokenError(str(exc)) from exc

    if payload["type"] != ACCESS_TOKEN_TYPE:
        raise TokenError("Tipo de token inválido.")

    try:
        return AccessTokenClaims(
            user_id=uuid.UUID(payload["sub"]),
            company_id=uuid.UUID(payload["cid"]),
            role=CompanyRole(payload["role"]),
            name=payload["name"],
        )
    except ValueError as exc:
        raise TokenError("Claims inválidas.") from exc


# ---------------------------------------------------------------------------
# Refresh token (opaco)
# ---------------------------------------------------------------------------

def generate_refresh_token() -> tuple[str, str]:
    """Retorna (token_em_texto, hash_sha256). Só o hash vai para o banco."""
    raw = secrets.token_urlsafe(48)
    return raw, hash_refresh_token(raw)


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def refresh_token_expires_at(*, persistent: bool) -> datetime:
    days = (
        settings.REFRESH_TOKEN_REMEMBER_DAYS
        if persistent
        else settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    return datetime.now(UTC) + timedelta(days=days)
```

**Regras:**
- **`algorithms=[...]` sempre explícito no `decode`.** Sem isso, um token forjado poderia declarar outro algoritmo no cabeçalho (ataque de *algorithm confusion*).
- **Todas as claims são obrigatórias.** Token sem `cid` ou `role` é rejeitado na decodificação, e não depois, com um `KeyError` no meio da rota.
- **`type` é verificado.** Garante que só tokens de acesso sejam aceitos no header `Authorization`.
- **`leeway=10`** tolera até 10 segundos de diferença de relógio entre servidores.
- **`role` inválido gera `TokenError`.** Se um papel for removido do enum no futuro, tokens antigos com esse papel param de funcionar em vez de passar adiante.
- **Refresh token não é JWT.** É um valor aleatório de 384 bits (64 caracteres), sem informação dentro. Tudo o que importa sobre ele (usuário, empresa, validade, revogação) está no banco. O SHA-256 dele tem 64 caracteres e cabe no `VARCHAR(255)` da coluna `token_hash`.
- **SHA-256 simples, sem sal, é suficiente** para o refresh token (diferente da senha), porque o valor original já é aleatório e longo. Não há como montar uma tabela de hashes pré-calculados para ele.
- **O `name` vai no JWT, conforme a RFC.** O conteúdo do JWT não é criptografado, só assinado: qualquer pessoa com o token consegue ler o nome. Isso é aceitável aqui porque o token fica só na memória do frontend. **Nenhum outro dado pessoal** (e-mail, telefone, CNPJ) deve entrar no token.

---

## 7. Cookie — `src/modules/auth/security/cookies.py`

```python
from datetime import datetime

from fastapi import Request, Response

from src.core.config import get_settings

settings = get_settings()


def set_refresh_cookie(
    response: Response, raw_token: str, *, persistent: bool, expires_at: datetime
) -> None:
    params = settings.refresh_cookie_params
    max_age = None
    expires = None
    if persistent:
        max_age = int((expires_at - datetime.now(expires_at.tzinfo)).total_seconds())
        expires = expires_at

    response.set_cookie(
        key=params["key"],
        value=raw_token,
        max_age=max_age,
        expires=expires,
        path=params["path"],
        domain=params["domain"],
        secure=params["secure"],
        httponly=params["httponly"],
        samesite=params["samesite"],
    )


def clear_refresh_cookie(response: Response) -> None:
    params = settings.refresh_cookie_params
    response.delete_cookie(
        key=params["key"],
        path=params["path"],
        domain=params["domain"],
        secure=params["secure"],
        httponly=params["httponly"],
        samesite=params["samesite"],
    )


def read_refresh_cookie(request: Request) -> str | None:
    return request.cookies.get(settings.REFRESH_COOKIE_NAME) or None
```

**Comportamento do "Lembrar de mim":**

| Opção na tela | Cookie | Validade no banco (`expires_at`) |
|---------------|--------|----------------------------------|
| Marcada (`persistent=True`) | Persistente, com `Max-Age` | `REFRESH_TOKEN_REMEMBER_DAYS` (30 dias) |
| Desmarcada (`persistent=False`) | **De sessão**, sem `Max-Age` nem `Expires` | `REFRESH_TOKEN_EXPIRE_DAYS` (7 dias) |

- Cookie de sessão é apagado pelo navegador quando ele é fechado. O `expires_at` no banco continua sendo o limite real, porque alguns navegadores restauram cookies de sessão ao reabrir ("continuar de onde parou").
- **`clear_refresh_cookie` precisa usar os mesmos `path`, `domain`, `secure` e `samesite` da gravação.** Se algum for diferente, o navegador trata como outro cookie e não apaga o original.

---

## 8. Validadores — `src/core/validators/`

### 8.1. CNPJ — `cnpj.py`

Suporta o formato numérico e o **alfanumérico** (IN RFB nº 2.229/2024, emitido desde julho de 2026).

**Algoritmo do dígito verificador:**
1. Cada um dos 12 primeiros caracteres vira número pelo código ASCII menos 48 (`'0'` → 0, `'9'` → 9, `'A'` → 17, `'Z'` → 42). Para CNPJs só numéricos, o resultado é idêntico ao cálculo antigo.
2. Primeiro DV: soma dos valores multiplicados pelos pesos `5,4,3,2,9,8,7,6,5,4,3,2`. Resto da divisão por 11: se for menor que 2, o DV é 0; senão, é 11 menos o resto.
3. Segundo DV: mesma conta sobre os 12 caracteres mais o primeiro DV, com os pesos `6,5,4,3,2,9,8,7,6,5,4,3,2`.

```python
import re

_FORMAT = re.compile(r"^[0-9A-Z]{12}[0-9]{2}$")
_STRIP = re.compile(r"[.\-/\s]")
_W1 = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_W2 = (6, *_W1)


def normalize_cnpj(value: str) -> str:
    """Remove pontuação e espaços e converte para maiúsculas."""
    return _STRIP.sub("", value).upper()


def _dv(base: str, weights: tuple[int, ...]) -> str:
    remainder = sum((ord(c) - 48) * w for c, w in zip(base, weights)) % 11
    return "0" if remainder < 2 else str(11 - remainder)


def is_valid_cnpj(value: str) -> bool:
    """Espera o valor já normalizado."""
    if not _FORMAT.fullmatch(value):
        return False
    if len(set(value)) == 1:  # 00000000000000, 11111111111111...
        return False
    first = _dv(value[:12], _W1)
    second = _dv(value[:12] + first, _W2)
    return value[12:] == first + second


def format_cnpj(value: str) -> str:
    """12ABC34501DE35 -> 12.ABC.345/01DE-35 (para exibição)."""
    return f"{value[:2]}.{value[2:5]}.{value[5:8]}/{value[8:12]}-{value[12:]}"
```

O algoritmo foi conferido com o exemplo oficial da Receita (`12.ABC.345/01DE-35`) e com CNPJs numéricos conhecidos (`11.222.333/0001-81`).

### 8.2. Telefone — `phone.py`

Telefones brasileiros, gravados só com dígitos: DDD (2) + número (8 ou 9).

```python
import re

_DIGITS = re.compile(r"\D")


def normalize_phone(value: str) -> str:
    digits = _DIGITS.sub("", value)
    if len(digits) in (12, 13) and digits.startswith("55"):  # +55 informado
        digits = digits[2:]
    return digits


def is_valid_phone(value: str) -> bool:
    """Espera o valor já normalizado."""
    if len(value) not in (10, 11):
        return False
    ddd, number = value[:2], value[2:]
    if "0" in ddd:  # DDDs válidos vão de 11 a 99, sem zero
        return False
    if len(number) == 9:
        return number[0] == "9"  # celular
    return number[0] in "2345"  # fixo
```

A regra do DDD (sem o dígito 0) é uma checagem de formato, não uma lista oficial. Ela barra erros de digitação comuns sem precisar manter a tabela da Anatel.

### 8.3. Tipos Pydantic — `types.py`

Tipos prontos para usar nos schemas das Specs 04 e 05. Cada um normaliza e valida em um só passo.

```python
from typing import Annotated

from pydantic import AfterValidator, EmailStr, StringConstraints

from src.core.validators.cnpj import is_valid_cnpj, normalize_cnpj
from src.core.validators.phone import is_valid_phone, normalize_phone
from src.modules.auth.security.password import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH


def _cnpj(value: str) -> str:
    value = normalize_cnpj(value)
    if not is_valid_cnpj(value):
        raise ValueError("CNPJ inválido.")
    return value


def _phone(value: str) -> str:
    value = normalize_phone(value)
    if not is_valid_phone(value):
        raise ValueError("Telefone inválido. Informe DDD e número.")
    return value


def _password(value: str) -> str:
    if not value.strip():
        raise ValueError("A senha não pode ser composta só de espaços.")
    return value


def _email(value: str) -> str:
    return value.strip().lower()


CNPJ = Annotated[str, AfterValidator(_cnpj)]
BRPhone = Annotated[str, AfterValidator(_phone)]
Password = Annotated[
    str,
    StringConstraints(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH),
    AfterValidator(_password),
]
NormalizedEmail = Annotated[EmailStr, AfterValidator(_email)]
PersonName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=150)]
TradeName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]
```

- **`NormalizedEmail` grava sempre em minúsculas**, o que casa com o `CHECK (email = lower(email))` da Spec 02.
- **`PersonName` e `TradeName`** respeitam os tamanhos das colunas (`VARCHAR(150)`) e removem espaços nas pontas.
- `EmailStr` depende do pacote `email-validator`, que já vem no `fastapi[standard]`.
- **Dependência cruzada:** `types.py` (em `core`) importa os limites de senha de `modules/auth`. Se isso incomodar, os limites podem ir para `core/validators/password.py`. Nesta spec eles ficam em `auth`, junto do hash, porque só a autenticação usa senha.

---

## 9. Rate limiting (registro, não implementação)

Login e cadastro são alvos naturais de força bruta. **Não faz parte desta spec**, mas fica o registro para uma spec futura:

- Limite por IP e por e-mail no `/auth/login` (ex.: 5 tentativas por minuto).
- Limite por IP no `/auth/register`.
- No Render, o IP real do cliente vem no header `X-Forwarded-For`. Ler o IP direto da conexão retornaria o IP do proxy do Render, e todos os usuários dividiriam o mesmo limite.

---

## 10. Seed — `scripts/seed.py`

Cria uma empresa, um usuário e o vínculo `admin` entre eles. Serve para ter um login funcionando no ambiente local antes da tela de cadastro existir, e para popular bancos de teste.

**Uso:**

```bash
# Docker Compose
docker compose exec backend uv run python -m scripts.seed \
  --name "Carlos Almeida" \
  --email admin@ristoapp.local \
  --company "RistoApp Matriz" \
  --cnpj 11.222.333/0001-81

# A senha é pedida no terminal, sem aparecer na tela.
```

**Parâmetros:**

| Parâmetro   | Obrigatório | Descrição |
|-------------|-------------|-----------|
| `--name`    | Sim | Nome do admin |
| `--email`   | Sim | E-mail do admin |
| `--company` | Sim | Nome fantasia da empresa |
| `--cnpj`    | Não | CNPJ, com ou sem pontuação |
| `--password`| Não | Se omitido, é pedido com `getpass`. Evitar passar na linha de comando, porque fica no histórico do terminal |

**Comportamento:**
1. **Bloqueado em produção.** Se `ENVIRONMENT=production`, o script encerra com erro. Em produção, o primeiro admin é criado pela tela de cadastro (Spec 04).
2. Valida os dados com os mesmos tipos da seção 8.3 (`NormalizedEmail`, `Password`, `CNPJ` etc.), para que o seed nunca grave algo que a API recusaria.
3. **Idempotente.** Se o e-mail já existe, informa e encerra sem erro, sem criar nada. Rodar duas vezes não duplica registros.
4. Cria empresa, usuário e vínculo na **mesma transação**. Se qualquer passo falhar, nada é gravado.
5. `terms_accepted_at` e `terms_version` ficam nulos. O aceite dos termos pertence ao fluxo de cadastro real.
6. Ao final, imprime o e-mail e o nome da empresa criados. **Nunca imprime a senha nem o hash.**

**Estrutura sugerida:**

```python
import argparse
import asyncio
import getpass
import sys

from pydantic import BaseModel
from sqlalchemy import select

from src.core.config import get_settings
from src.core.database.session import AsyncSessionLocal
from src.core.validators import CNPJ, NormalizedEmail, Password, PersonName, TradeName
from src.modules.auth.database.model import Company, CompanyMember, CompanyRole, User
from src.modules.auth.security.password import hash_password


class SeedInput(BaseModel):
    name: PersonName
    email: NormalizedEmail
    password: Password
    company: TradeName
    cnpj: CNPJ | None = None


async def run(data: SeedInput) -> None:
    async with AsyncSessionLocal() as session, session.begin():
        exists = await session.scalar(select(User.id).where(User.email == data.email))
        if exists:
            print(f"Usuário {data.email} já existe. Nada foi criado.")
            return

        company = Company(trade_name=data.company, document=data.cnpj)
        user = User(
            name=data.name,
            email=data.email,
            password_hash=await hash_password(data.password),
        )
        session.add_all([company, user])
        await session.flush()
        session.add(
            CompanyMember(user_id=user.id, company_id=company.id, role=CompanyRole.ADMIN.value)
        )

    print(f"Criado: {data.email} como admin de '{data.company}'.")


def main() -> None:
    if get_settings().is_production:
        sys.exit("O seed não pode ser executado em produção.")
    # argparse -> getpass (se --password ausente) -> SeedInput(...) -> asyncio.run(run(...))
    ...


if __name__ == "__main__":
    main()
```

---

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