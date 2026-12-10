# Verificação do caso C8 — compra mais cara depois da OP

> **Arquivado em 2026-12-10.** Verificação já concluída. Lido só para histórico, fora do índice. Estado atual: [SUMMARY](../SUMMARY.md); decisões: [SUMMARY.md](../SUMMARY.md).

_Feita em 2026-12-07 (skill `verify`), a pedido do usuário, no computador dele (`C:/dev/ristoapp`), com Docker. Fecha a pendência "C8 no navegador" do [PROGRESSO](PROGRESSO-CONTAGEM-E-ETIQUETA.md) §8.5, item 7, e completa o C8 da [verificação C1 a C11](VERIFICACAO-C1-C11.md). Só verificação: nenhum código mudou._

- **Commit verificado:** `bd830f9` (`feat/count-and-label`, igual ao `origin`).
- **Caso:** [acordo §3.2](../ACORDO-CONTAGEM-E-ETIQUETA.md) e [planejamento §6](../COMO-FUNCIONA.md): "Compra mais cara depois da OP · CMV R$ 69,00 · físico igual · R$ 12,00 de diferença de preço caem no CMV".

## Resumo

| Resultado | O quê |
|-----------|-------|
| ✅ R$ 69,00 | **O valor do acordo foi reconstruído e provado**: CMV fechado do ciclo CT-0001 → CT-0002 = R$ 69,00, na API e nas telas (relatório da contagem e CMV por período) |
| ✅ R$ 12,00 | Contraprova com a mesma compra **antes** da OP: CMV R$ 57,00. A diferença, R$ 12,00, é o preço novo sobre os 8 kg da OP |
| ✅ Físico igual | Tomate 16 kg no sistema = 16 kg na prateleira. Estoque inicial + compras − final = 160,00 + 125,00 − 216,00 = R$ 69,00 |
| ✅ Telas | Relatório, CMV por período, Movimentações e Estoque mostram os mesmos números da API. Os "Bloqueios de tela" da verificação C1 a C11 não existem mais neste commit |
| ⚠️ Exibição | O relatório não diz de onde vêm os R$ 12,00 (observação O1). Não é erro de cálculo |

**Status do C8:** passa de "✅ parcial (princípio)" para **✅**, com o número do acordo.

## O cenário reconstruído

A verificação C1 a C11 não chegou aos R$ 69,00 porque o acordo não traz os dados de entrada (o script da simulação está fora do repositório). Estes dados, montados sobre a semana-base, chegam ao número e aos R$ 12,00 ao mesmo tempo:

| Passo | O que acontece | Tomate no sistema |
|-------|----------------|-------------------|
| Abertura | Tomate 20 kg a R$ 8,00 (R$ 160,00); molho zerado. Contagem completa CT-0001 valida esse estado | 20 kg · média R$ 8,00 |
| OP | Molho de tomate: ficha de 8 kg de tomate para 5 kg, concluída em 10 porções de 0,5 kg. O lote nasce pela média **do momento**: 8 × 8,00 = R$ 64,00 (R$ 12,80/kg). O tomate não baixa | 20 kg · R$ 8,00 |
| Compra mais cara | 10 kg a R$ 12,50 (R$ 125,00), depois da OP | 30 kg · média (160 + 125) ÷ 30 = **R$ 9,50** |
| Salada | Usa 6 kg de tomate. Nada é registrado | 30 kg |
| Fechamento | CT-0002 completa: tomate 16 kg e as 10 porções do molho lidas. Enviar e validar | — |
| Validação | Baixa 14 kg pela média: 14 × 9,50 = **R$ 133,00** | 16 kg · R$ 152,00 |

**Conta:** bruto contado R$ 133,00 − semi produzido R$ 64,00 = **R$ 69,00**. Desses, R$ 57,00 são a salada (6 kg × R$ 9,50) e **R$ 12,00** são os 8 kg da OP, que entraram no lote a R$ 8,00 e saíram do livro a R$ 9,50 (8 × 1,50).

**Contraprova:** o mesmo roteiro com a compra lançada antes da OP. O lote nasce a 8 × 9,50 = R$ 76,00 (R$ 15,20/kg), e o CMV é 133,00 − 76,00 = R$ 57,00.

Qualquer compra que leve a média a R$ 9,50 dá o mesmo resultado (por exemplo, 20 kg a R$ 11,00). Se a simulação original usou outros números, o resultado e a regra são os mesmos. A montagem da verificação C1 a C11 (15 kg depois da OP, R$ 60,00 contra R$ 48,00) provou o mesmo efeito com outro total.

## Ambiente

- Opção B da skill `verify`: `docker compose up -d --build` (frontend 5173, backend 8000, Postgres 5432). A stack estava parada e as portas livres.
- O checkout deste computador estava 110 commits atrás do `origin` (`2295389`). Foi alinhado com `git pull --ff-only` e a stack foi reconstruída. Banco local levado de `76c98ea50f7d` ao head `c8c1681ad041` com `alembic upgrade head` (cinco migrações da série). Nenhum `downgrade`.
- Dados pela API pública, com um cliente em Python no scratchpad (fora do repositório). Telas pelo painel do navegador do app, como admin.
- Contas fictícias, uma empresa por cenário, só o admin: `verif.c8.3122@example.com` (C8) e `verif.c8ctl.3741@example.com` (contraprova). CNPJs fictícios gerados; senha não registrada. As contas e os dados **ficam no banco local**. Também ficam as empresas de uma primeira rodada no commit antigo (`verif.c8.5281@`, `verif.c8ctl.9608@`, que deram os mesmos R$ 69,00 e R$ 57,00) e uma empresa só com o tomate, de uma tentativa que parou na ficha sem modo de conservação (`SHELF_LIFE_REQUIRED`, regra certa).

## Fluxos

| # | Fluxo | Esperado | Resultado | Evidência |
|---|-------|----------|-----------|-----------|
| 1 | Cadastro, tomate com saldo inicial, ficha do molho | Tomate 20 kg, R$ 160,00 | ✅ | "Saldo inicial" +20 kg, R$ 160,00, R$ 8,00/kg |
| 2 | CT-0001 completa (tomate 20 kg, molho sem etiquetas), enviar e validar | Abertura do ciclo, sem pendências | ✅ | Pendências vazias, `completeness: complete` |
| 3 | OP do molho 5 kg, concluída em 10 porções | Lote OP-2026-001 a R$ 64,00; tomate segue 20 kg | ✅ | "Entrada de produção" +5 kg, R$ 64,00, R$ 12,80/kg |
| 4 | Compra de 10 kg a R$ 12,50 depois da OP | Tomate 30 kg, média R$ 9,50 | ✅ | "Entrada" +10 kg, R$ 125,00; API: `average_cost` 9,50, `stock_value` 285,00 |
| 5 | CT-0002 completa: tomate 16 kg e 10 etiquetas lidas, enviar | Sem pendências nem avisos | ✅ | `required`, `unread_labels`, `warnings` e `missing_at_closing` vazios |
| 6 | Validar e baixar | Tomate −14 kg, −R$ 133,00; molho igual | ✅ | Movimentações: "Consumo da contagem" −14 kg, R$ 133,00, R$ 9,50/kg, "Contagem CT-0002" |
| 7 | Saldos depois | Tomate 16 kg (R$ 152,00); molho 5 kg (R$ 64,00) | ✅ | Tela de Estoque: "16 kg · contado hoje · R$ 152,00" e "5 kg · R$ 64,00"; total R$ 216,00 |
| 8 | Ciclo na API do relatório | Fechado, R$ 69,00 | ✅ | `cycle_status: closed`; `opening_value` 160,00, `entries_value` 125,00, `closing_value` 216,00, `total` 69,00; partes: bruto 133,00, semi produzido 64,00, o resto 0 |
| 9 | Relatório da contagem na tela | "CMV fechado" R$ 69,00 | ✅ | "SALDO INICIAL R$ 160,00 + COMPRAS R$ 125,00 − SALDO FINAL R$ 216,00 = CMV FECHADO R$ 69,00"; "Soma dos insumos R$ 133,00 − semi produzido R$ 64,00 … = CMV fechado R$ 69,00" |
| 10 | CMV por período na tela (semana atual) | R$ 69,00, 1 ciclo | ✅ | "CMV DO PERÍODO · CMV fechado · R$ 69,00"; "CICLOS FECHADOS 1"; linha "CT-0002 · R$ 69,00 · Fechado" |
| 11 | CMV por período na API (01/12 a 07/12) | R$ 69,00 | ✅ | `total` 69,00, um ciclo CT-0001 → CT-0002 |
| 12 | Contraprova (compra antes da OP), pela API | Lote R$ 76,00; CMV R$ 57,00 | ✅ | Lote a R$ 15,20/kg; ciclo `total` 57,00 (`semi_produced` 76,00, `closing_value` 228,00); CMV por período R$ 57,00 |
| 13 | Diferença entre os dois | R$ 12,00 | ✅ | 69,00 − 57,00 |

### Console e rede

- Um `401` em `POST /auth/refresh` antes do primeiro login (sem sessão no painel): esperado.
- Relatório, CMV por período, Movimentações e Estoque: todas as chamadas à API com `200`. Nenhum erro de parse na tela.

## Suíte completa do backend

Não rodada nesta sessão. Uma rodada local começou e foi interrompida porque o usuário já tinha rodado a suíte completa em outro lugar. O resultado dessa rodada não está registrado aqui. A última registrada no repositório é a da [verificação C1 a C11](VERIFICACAO-C1-C11.md) (`3c7e0b2`: 2702 passando, 0 falhando). Depois dela, o backend recebeu commits (decisão 168, prévia das pendências, perda pelo lote no aparelho).

## Achados

| # | Gravidade | Onde | O que acontece | Sugestão |
|---|-----------|------|----------------|----------|
| O1 | Baixa (exibição) | Relatório da contagem, "Composição do CMV" e "Consumo por insumo" | A tela mostra Tomate R$ 133,00 e "Semi produzido −R$ 64,00". A API valora o estimado das OPs pela média atual (`estimated_value` R$ 76,00), que a tela não mostra. Os R$ 12,00 de diferença de preço ficam dentro do CMV sem nome: quem lê não sabe que vieram da compra mais cara depois da OP | Decidir se vale uma nota ("diferença de preço depois da produção") na composição. Decisão de produto: não mexido |
| O2 | Baixa (texto) | Relatório, coluna "% DO CMV" | O Tomate aparece com "100%" do CMV, mas R$ 133,00 é 193% dos R$ 69,00 do ciclo: a porcentagem é sobre a soma dos insumos, não sobre o CMV fechado | Trocar o título para "% do consumo" ou calcular sobre o CMV fechado |

Nenhum erro de cálculo. O comportamento é o do acordo: o lote guarda o custo do momento da OP, e a diferença de preço do bruto cai no CMV do ciclo.

## Não verificado

- **Contraprova na tela:** só pela API (empresa separada; os números são os mesmos da tela do C8, trocado o semi produzido).
- **Outros papéis e aparelho:** fora do caso. O C8 é cálculo; foi feito com o admin.
- **Simulação original:** os dados de entrada do acordo não estão no repositório. Os números acima chegam ao mesmo resultado.
