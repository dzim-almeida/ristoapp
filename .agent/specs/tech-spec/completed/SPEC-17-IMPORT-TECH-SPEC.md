# Tech-spec 17 — Importação de fichas técnicas pelo template

| Campo | Valor |
|---|---|
| Status | Concluída (2026-12-08) |
| Camada | Backend e frontend |

## Escopo

Importar pratos finais em Excel com blocos repetidos do modelo de Entradas. Cada bloco traz campos rotulados e uma tabela de ingredientes. A associação dos cabeçalhos de composição é reaplicada aos blocos. O PDF serve como referência do modelo.

## Aceite

- Admin e estoquista podem baixar o modelo, enviar Excel, associar colunas, revisar e selecionar pratos válidos.
- A prévia identifica inconsistências por prato. Ingredientes e categorias são associados aos registros da empresa. Repetições do mesmo ingrediente consolidam as quantidades.
- A confirmação revalida o arquivo, registra o lote selecionado em uma transação e retorna para Fichas Técnicas.
- Custo teórico segue os custos do estoque. Os preços e o markup são validados pelo cadastro existente.

## Arquivos afetados

Leitor tabular compartilhado, serviço e rotas de fichas técnicas, tela e serviço de importação, rota, visão geral e testes do fluxo.

> **Revisão (2026-12-12) — [Tech-spec 21](./SPEC-21-FRONT-RECIPE-CATEGORY-GROUPS-TECH-SPEC.md):** a importação não cria nem reativa categoria. A prévia não traz mais `category_action` nem `can_manage_category`; o erro de categoria vem da API (categoria ativa e no grupo Pratos) e, para o admin, a linha mostra o link "Abrir Categorias de Ficha" (nova aba, `?grupo=pratos`). O texto de apoio passa a "A categoria precisa estar ativa e no grupo Pratos; os insumos, ativos."
