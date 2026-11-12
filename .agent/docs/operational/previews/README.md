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
