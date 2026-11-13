# Previews — `operational` (Modo Operacional)

Telas em HTML estático e SVG, usadas como referência de fluxo e inspiração visual. Não são o código da aplicação: a implementação segue a organização do sistema (`features/operational/`, `shared/`) e o sistema de design, conforme as premissas da [série de specs](../../../specs/operational/README.md).

> **Revisão 1 (2026-11-13):** previews alinhados à revisão 1 do [acordo](../ACORDO.md).
> - **Casca:** as telas do aparelho (01 a 14, 24 e 25) usam a casca do dispositivo, sem identidade de pessoa. "Meu PIN" (21 a 23) é de um cozinheiro.
> - **Indicador de etapas:** duas barras de progresso, com o rótulo de cada etapa e "Etapa N de 2".
> - **Conclusão:** ganhou o "Modo de conservação".
> - **Pré-seleção:** é quem abriu a OP.
> - **Lotes e perda de vencidos:** o lote usado é OP-2026-003 (Lasanha), e a perda de vencidos é um lote por vez.
> - **Pareamento:** mostra uma mensagem única de erro, sem contador de tentativas, e uma tela de bloqueio por excesso de tentativas.
> - **Admin:** "Cadastrar dispositivo", com coluna "Último uso" e alertas dos últimos 7 dias.
> - **Responsável:** a lista do aparelho ganhou a coluna "Responsável", e saiu a tela de histórico de responsáveis.
> - **Telas novas:** separação com cozinheiro declarado (25), lotes no aparelho (26), lista de cozinheiros vazia (27) e cadastro do dispositivo (28).

Abrir `index.html` no navegador. Ele reúne quatro seções, cada uma embutida por `iframe`:

| Arquivo | Conteúdo | Decisões |
|---------|----------|----------|
| `production-real-screens.html` | Produções no app e no dispositivo, separação no dispositivo e configurações de dispositivos | 34, 35, 42, 43, 48, 50 |
| `operational-screens.html` | Pareamento, dispositivo revogado, administração e alertas, Meu PIN | 4 a 6, 19 a 26, 54 |
| `telas-acoes-protegidas.html` | Descarte de lote e perda de vencidos | 43, 45, 53 |
| `telas-responsavel-pin.html` | Nova Produção com responsável declarado, conclusão, cancelamento e perda com PIN, estados de PIN | 43, 45, 47, 48, 50 |

## Telas em SVG (tamanho de tablet)

A pasta `svg/` tem cada tela em SVG, em 1280 × 800 (tablet na horizontal). Os modais aparecem sobre a lista de produções do aparelho, com o escurecimento do modal.

| Arquivo | Tela |
|---------|------|
| `01-nova-producao-responsavel.svg` | Nova Produção no aparelho, com o responsável declarado (faixa LIFO, sem PIN) |
| `02` a `04` | Concluir produção: dados (com modo de conservação), responsável e PIN, grade completa ("Outros") |
| `05` e `06` | Cancelar produção: tipo e justificativa, responsável e PIN |
| `07` | Cancelar por perda ("Registrar perda"): responsável e PIN |
| `08` e `09` | Descarte de lote: revisão, responsável e PIN |
| `10` e `11` | Perda do separado vencido (um lote): revisão, responsável e PIN |
| `12` a `14` | Estados de PIN: incorreto, cozinheiro bloqueado, dispositivo bloqueado |
| `15` a `18` | Pareamento (vazio, código inválido ou expirado, bloqueio por tentativas) e dispositivo desativado |
| `19` e `20` | Administração: lista de dispositivos com último uso e alertas; novo código para um aparelho |
| `21` a `23` | Meu PIN do cozinheiro: cadastro, senha incorreta e sucesso |
| `24` | Produções no aparelho, com a coluna "Responsável" e o menu da linha aberto |
| `25` | Separação: escolha do cozinheiro declarado, sem PIN |
| `26` | Lotes e validade no aparelho, com o menu do lote (reimprimir sem PIN, descartar com PIN) |
| `27` | Identificação sem nenhum cozinheiro com PIN cadastrado |
| `28` | Administração: cadastro do dispositivo com nome |

As fontes são Inter, com fallback para Helvetica e Arial. Sem a Inter instalada, o texto pode ter largura um pouco diferente.
