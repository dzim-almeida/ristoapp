# ADR-002 — Importação de arquivo: envio multipart, leitura no servidor, arquivo não guardado e sem estado entre os passos

| Campo | Valor |
|-------|-------|
| Status | **Aceita** (2026-11-19, pelo usuário; a ADR-001 com a senha do admin no estorno) |
| Módulos | `sales`, `rules/api-contract.md` |
| Decisores | Jardel Batista |
| Substitui | Nada. Acrescenta uma exceção à premissa implícita de que todo corpo da API é JSON |
| Afeta | `rules/api-contract.md` (nova seção "Upload"); `frontend/src/shared/api/client.ts` (uso do cliente para `FormData`) |

---

## 1. Contexto

O módulo `sales` recebe o relatório de vendas do caixa em CSV ou Excel. É o **primeiro arquivo enviado** ao backend: hoje todo corpo da API é JSON (`api-contract` §3), o cliente HTTP do frontend fixa `Content-Type: application/json` (`client.ts:20`), o backend não limita o tamanho do corpo e não há biblioteca de Excel. O `python-multipart` já está no `uv.lock`, via `fastapi[standard]`.

O fluxo tem quatro telas (envio, pareamento, conferência, confirmação), e as duas últimas precisam das linhas lidas. Por decisão do usuário não há rascunho no servidor (acordo, decisão 9), e o arquivo não deve ficar guardado: é um dado do restaurante que não é necessário depois da baixa.

## 2. Decisão

1. **Envio multipart.** `POST /api/v1/sales/imports` recebe `multipart/form-data` (arquivo, e opcionalmente o mapeamento de colunas). É a única rota multipart do projeto por enquanto. As demais, inclusive a confirmação, continuam JSON.
2. **Leitura no servidor.** O backend lê o arquivo em memória, valida formato, tamanho (5 MB), linhas (5.000) e colunas, e devolve as linhas já normalizadas em JSON. O corpo é lido com teto antes de qualquer leitura; no `.xlsx` há também teto de tamanho descompactado.
3. **O arquivo não é guardado.** Fica só o nome, o tamanho e o SHA-256, gravados no lançamento confirmado. Não há armazenamento de arquivos, nem limpeza a manter.
4. **Sem estado no servidor entre os passos.** O envio devolve as linhas, o hash, o nome e a hora do envio. A tela guarda e repassa esses dados na conferência e na confirmação, como vieram, sem selo assinado. Recarregar a página significa reenviar o arquivo; os vínculos e o perfil de colunas continuam salvos.
5. **Confirmação em rota única**, em JSON, com as linhas, o período e a origem (`file` ou `manual`), para a importação e o registro manual.

## 3. Alternativas consideradas

| Alternativa | Por que não |
|-------------|-------------|
| **Ler o arquivo no navegador** (por exemplo uma biblioteca de planilha no frontend) | Dependência pesada no bundle e nenhuma validação do servidor sobre o que chega à baixa |
| **Guardar o arquivo no servidor** | Exige armazenamento, limpeza e proteção de um dado do restaurante sem uso depois da baixa |
| **Rascunho persistido** (linhas lidas no banco) | Decisão do usuário (lote 1, item 2): não quer o custo de um estado a limpar e a retomar |
| **Selo assinado nas linhas devolvidas** (`import_token`) | Protege só contra adulteração deliberada do próprio admin, que já poderia lançar à mão. Custa um segredo novo no `Settings` e o tratamento de selo vencido |
| **Reenviar o arquivo em cada passo** | Divide a confirmação em dois caminhos (arquivo e manual) e sobe o mesmo arquivo três vezes |

## 4. Consequências

### 4.1. Positivas

- Nenhum dado de arquivo fica no servidor depois da baixa.
- Importação e registro manual convergem na mesma confirmação.
- Sem segredo novo no deploy.

### 4.2. Negativas e limitações

- Quem recarrega a página perde as linhas lidas e reenvia o arquivo.
- O hash e a hora do envio vêm do cliente na confirmação. Não há como o servidor provar que o arquivo é o mesmo, só que o hash não repete um lançamento ativo. Aceito: o único prejudicado por adulterar seria o próprio admin.
- Primeira exceção ao "todo corpo é JSON": a `api-contract` precisa de uma seção própria, e o teste do cliente HTTP precisa cobrir o `FormData`.

## 5. Atualizações propostas após a aprovação

- `rules/api-contract.md`: seção "Upload de arquivo" com a rota multipart, os limites e o formato do erro.
- `backend/pyproject.toml`: a dependência `openpyxl` para ler `.xlsx` (confirmada pelo usuário em 2026-11-18, acordo §6.1), instalada na Sales 02 depois do teste descartável. **Cumprido em 2026-11-19:** `openpyxl` 3.1.5 instalado depois do teste descartável (Sales 02, revisão 1).

## 6. Como reverter

Trocar para rascunho persistido ou para arquivo guardado muda só o `sales` (nova tabela e rotas de retomada). Não há outro módulo que dependa deste desenho.
