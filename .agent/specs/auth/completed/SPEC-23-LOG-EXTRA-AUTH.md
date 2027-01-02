# Auth 23 — Campos `extra` nos logs

| Campo        | Valor |
|--------------|-------|
| Status       | Concluída (2027-01-02) |
| Camada       | Backend (`core/logging.py`) |
| Dependências | — |
| Bloqueia     | Auth 25, Auth 26 (auditoria dos bloqueios) |
| Referência   | [roteiro](../ROADMAP-LOGIN-SECURITY-OWNER.md), correção (a) |

## 1. Objetivo

Os eventos do sistema levam os dados em `extra={...}`, e os formatos de `core/logging.py` os descartam: `refresh_token_reuse_detected` aparece no log sem usuário nem IP. Passar a escrevê-los, sem deixar segredo passar.

## 2. Arquivos afetados

| Arquivo | Ação | O quê |
|---------|------|-------|
| `backend/src/core/logging.py` | alterar | `ExtraFormatter` nos dois formatos |
| `backend/tests/core/test_logging.py` | alterar | casos da §6 |

Nenhum `logger.*` dos módulos muda.

## 3. Especificação técnica

`class ExtraFormatter(logging.Formatter)`: usa o texto do formato de hoje e acrescenta ` | chave=valor chave=valor`, em ordem alfabética, com os atributos do `LogRecord` que não são padrão.

- **Padrão:** as chaves de `logging.makeLogRecord({}).__dict__`, mais `message` e `asctime`.
- **Valor:** `json.dumps(value, ensure_ascii=True, default=str)`, cortado em 300 caracteres. O JSON escapa quebras de linha e caracteres de controle: `device_info` vem do `User-Agent`, e sem isso um cliente forjaria linhas do log.
- **Chave sensível vira `"[redacted]"`:** nome igual a, ou terminado em `_` mais, um destes: `password`, `token`, `secret`, `code`, `pin`, `cookie`, `authorization`, `hash`, `email`, `phone`, `cnpj`, `document`. É a segunda barreira: a regra continua sendo não passar isso no `extra`. `token_id` e `user_id` passam.
- Os campos entram na primeira linha, antes do traceback. Sem `extra`, a linha é a de hoje.
- No `LOGGING_CONFIG`, os dois formatos ganham `'()': ExtraFormatter` com `'fmt'` (em configuração por fábrica a chave é `fmt`, não `format`).

## 4. Decisões desta spec

1. Os `extra` de todos os módulos foram conferidos em 2027-01-02: só ids, contagens e enums, mais `client_ip` e `device_info` no alerta de reuso de token, que precisam aparecer. Nenhum leva nome, e-mail ou senha.
2. Sem biblioteca nova e sem log em JSON: o formato de hoje continua legível no Render.

## 5. Critérios de aceite

- [x] `refresh_token_reuse_detected` sai com `user_id`, `token_id` e `client_ip` na linha.
- [x] Nenhum valor de chave sensível aparece.
- [x] Uma quebra de linha num valor não cria outra linha no log.

## 6. Casos de teste

`test_logging.py`: **01** campos em ordem, depois da mensagem; **02** sem `extra`, linha igual à de antes; **03** (parametrizado) cada chave sensível e uma com prefixo (`reset_code`) → `[redacted]`; **04** `token_id`, `user_id` e `attempts` passam; **05** `"a\nb"` fica numa linha só; **06** valor de 1000 caracteres é cortado; **07** `uuid.UUID` e `datetime` não quebram; **08** com exceção, os campos vêm antes do traceback; **09** os handlers de `LOGGING_CONFIG` usam o `ExtraFormatter` depois de `setup_logging()`.

## 7. Notas da implementação (2027-01-02)

- **Valor que não serializa** (estrutura circular, chave de dicionário que não é texto, `__str__` que falha): sai como `"[unserializable]"` e o resto da linha é escrito. Sem isso o `logging` perderia a linha inteira.
- **Dicionário ou lista em `extra`:** a máscara olha só o nome do campo, não o que há dentro. Nenhum `logger.*` passa hoje chave sensível aninhada (o único dicionário é `moved`, em `inventory_item_unit_changed`, com contagens por tipo de registro).
- **`file_hash`** (`recipes_import_confirmed`) termina em `_hash` e sai mascarado, pela regra da §3.
- Fora da lista: `backend/src/core/README.md` — a linha do `logging.py` cita o `ExtraFormatter`.
