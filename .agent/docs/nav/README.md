# 🧭 Navegação — RistoApp

Série **NAV** (`@/specs/nav/`): as rotas da área autenticada do frontend. Liga o `MainLayout` (série UI) ao router e dá a cada módulo do sistema (Painel, Estoque, Movimentações, Contagem, Compras, Configurações) a sua rota, o seu item na sidebar e a sua view.

> Rascunho criado pelo agente ao preparar a NAV-01 (módulo novo pede `README.md`, ver `@/docs/README.md`). O time pode reescrevê-lo.

## Princípios (NAV-01 §4)
- **Uma fonte só para a navegação:** a sidebar, o breadcrumb, o título da aba e a tela "em desenvolvimento" leem o `meta` da rota (`title`, `nav`). Módulo novo = rota nova com `meta`, sem tocar no layout (UI-03, R1).
- **Cada módulo é dono das suas rotas** (`features/<módulo>/route.ts`); o router central só as junta sob o `MainLayout`.
- **Uma view por módulo**, mesmo enquanto todas mostram "em desenvolvimento": a spec de cada módulo troca só a sua view.
- **Carregamento sob demanda** do `MainLayout` e de cada módulo: quem abre o login não baixa a área interna.
- **Área interna protegida por padrão:** a guarda da Spec 12 exige sessão em toda rota que não seja pública.
