# Previews — `operational` (Modo Operacional)

Telas em HTML estático, usadas como referência de implementação. Não são o código da aplicação: a implementação segue a organização do sistema (`features/operational/`, `shared/`), e os previews servem de inspiração visual e de fluxo.

Abrir `index.html` no navegador. Ele reúne quatro seções, cada uma embutida por `iframe`:

| Arquivo | Conteúdo | Decisões |
|---------|----------|----------|
| `production-real-screens.html` | Produções no app, Produções no dispositivo, separação no dispositivo e configurações de dispositivos | 35, 36, 39, 42, 43 |
| `operational-screens.html` | Pareamento, dispositivo revogado, alertas de bloqueio e Meu PIN | 4, 5, 6, 19 a 26 |
| `telas-acoes-protegidas.html` | Descarte de lote e perda de vencidos | 43, 45 |
| `telas-responsavel-pin.html` | Nova Produção com responsável provisório, conclusão com PIN, cancelamento, perda, histórico de responsáveis e estados de PIN | 40, 43, 45, 47, 48 |

Estados de PIN (incorreto, cozinheiro bloqueado e dispositivo bloqueado) estão na seção 6 de `telas-responsavel-pin.html`. Devolução com tela própria e design para celular ficam para depois.

## Telas em SVG (tamanho de tablet)

A pasta `svg/` tem cada tela final em SVG, em 1280 × 800 (tablet na horizontal). Modais aparecem sobre a tela real de fundo, com o escurecimento do modal. Os arquivos seguem a ordem de revisão:

| Arquivo | Tela |
|---------|------|
| `01-nova-producao-responsavel.svg` | Nova Produção, com o componente de responsável (faixa LIFO) |
| `02` a `04` | Concluir produção: dados, responsável e PIN, grade completa ("Outros") |
| `05` e `06` | Cancelar produção: tipo e justificativa, responsável e PIN |
| `07` | Registrar perda: responsável e PIN |
| `08` a `11` | Descarte de lote e perda de vencidos: revisão e responsável e PIN |
| `12` a `14` | Estados de PIN: incorreto, cozinheiro bloqueado, dispositivo bloqueado |
| `15` a `18` | Pareamento (vazio, código incorreto, expirado) e dispositivo revogado |
| `19` e `20` | Administração: lista de dispositivos e código de pareamento |
| `21` a `23` | Meu PIN: cadastro, senha incorreta e sucesso |
| `24` | Produções no dispositivo, com o menu da linha aberto |
| `25` | Histórico de responsáveis da OP |

As fontes são Inter, com fallback para Helvetica e Arial. Sem a Inter instalada, o texto pode ter largura um pouco diferente.
