---
name: design
description: Implementa telas e componentes do RistoApp com máxima fidelidade ao Figma, lendo o frame pelo Figma MCP (medidas, textos e auto-layout exatos) com um SVG exportado do frame como plano B. Mapeia tudo para os tokens do style.css e os componentes Base*, e termina com verificação visual lado a lado no navegador. Use em qualquer tarefa com tela ou componente visual.
---

# Skill `design` — fidelidade ao Figma

> Caminhos com `@/` são relativos a `.agent/`.

## 0. Fontes, em ordem de autoridade

1. **Spec ativa** (ex.: Spec 10 login, 11 cadastro): textos, comportamento, estados, responsividade.
2. **Frame no Figma, lido pelo Figma MCP**: aparência (layout, espaçamentos, cores, tipografia, raios, sombras) com os valores exatos do arquivo.
3. **SVG exportado do mesmo frame**, só como **plano B** quando o MCP não está disponível (§1.4). O repositório não guarda mais SVGs em `docs/`: peça a exportação ao usuário.
4. **Spec UI-01** (`@/specs/components/`): tokens de design (§7), convenções dos componentes (§8), **divergências já conhecidas do Figma** (§9) e especificação de cada `Base*` (§10).
5. `frontend/src/shared/assets/style.css`: tokens já implementados.

Se o Figma contradiz a spec, a spec vence no comportamento e no texto. Na aparência, **pergunte**.

### 0.1. Relação com as skills do plugin do Figma

O MCP do Figma exige carregar a skill `figma-design-to-code` antes de chamar `get_design_context`. Carregue-a: ela ensina a **usar a ferramenta**. O que implementar e como continua vindo desta skill, da spec e das `@/rules/`. Em conflito, o Harness vence (hierarquia do `AGENT.md` §3). Na prática:

- O código que o MCP devolve (React + Tailwind com valores arbitrários) é **fonte de medidas**, nunca código para copiar.
- Assets: seguem o §2.4 desta skill, e não o download automático sugerido pela skill do Figma.

---

## 1. Entender o design antes de codar

### 1.1. Achar o frame

O link do frame (com `node-id`) vem, nesta ordem, da linha "Referência" da spec ativa, do `@/docs/{module}/figma/LINKS.md` (mantido pelo time) ou do usuário. **Não adivinhe `node-id`.** Sem link, peça ao usuário ou use o plano B (§1.4) e diga isso no relatório.

Do link `https://www.figma.com/design/<fileKey>/<nome>?node-id=201-2` saem `fileKey` e `nodeId` (`201:2`).

### 1.2. Ler o frame pelo MCP

Chame em paralelo:

| Ferramenta | Para quê |
|------------|----------|
| `get_metadata` | Árvore de camadas: nomes, `node-id`, posição e tamanho de cada bloco |
| `get_design_context` (`clientFrameworks: "vue"`, com screenshot) | Textos, fonte, peso, tamanho, altura de linha, cores, `gap`/`padding` do auto-layout, raios, bordas e sombras |
| `get_variable_defs` | Variáveis do Figma usadas no frame (nomes de tokens) |

Se o `get_design_context` avisar que a resposta está resumida (frame grande), chame-o de novo **para cada bloco** (sidebar, header, conteúdo, footer) pelos `node-id` do `get_metadata`.

Ao ler a resposta:
- **Posição absoluta** no código (`absolute`, `top-[935px]`) só diz onde o bloco caiu no frame. Na implementação, vira layout de fluxo (`flex`/`grid` + `gap`), a não ser que a spec peça posição fixa.
- **Padding + borda:** `px-[15px]` com `border` de 1 px ocupa 16 px. Some os dois antes de escolher o token.
- **Variáveis vazias** (`{}`) significam que o arquivo usa hex solto. O mapeamento para tokens é manual, pelo hex exato (§2.1).
- **Textos** do Figma devem bater com a spec. Se forem diferentes, a spec vence. Se a diferença parecer erro da spec, pergunte.

### 1.3. Ver a tela

Olhe o screenshot devolvido pelo `get_design_context` (ou peça um com `get_screenshot`) antes dos detalhes. A largura do frame no `get_metadata` é a **largura de referência** (hoje: 1280 px). Toda comparação visual é feita nessa largura.

### 1.4. Plano B: extrair do SVG

Peça ao usuário o SVG exportado do frame e guarde-o fora do repositório (scratchpad). As exportações antigas, removidas de `docs/{module}/figma/` em 2026-12-21, estão no histórico do git (`git log --diff-filter=D --name-only -- '.agent/docs/*.svg'`) e podem estar desatualizadas.

Use só quando o MCP não estiver disponível (sem autenticação, sem link, limite de uso), e diga isso no relatório. No SVG, os textos estão **convertidos em curvas** (não há `<text>`). Portanto:
- **Conteúdo textual** vem da spec, nunca "lido" do desenho. Se a spec não tiver o texto, pergunte.
- **Tamanho de fonte**: estime pela altura das letras no screenshot e confirme com a escala tipográfica da UI-01. A estimativa erra em 1–2 px. Marque os valores estimados como "estimado" no inventário.

Abra o SVG no navegador (`file:///<pasta>/<arquivo>.svg`) e extraia do XML:
```bash
# Cores usadas (preenchimento e contorno)
grep -oE '(fill|stroke|stop-color)="#[0-9A-Fa-f]{3,8}"' "<arquivo>.svg" | sort | uniq -c | sort -rn
# Raios de borda
grep -oE 'rx="[0-9.]+"' "<arquivo>.svg" | sort | uniq -c
# Sombras e filtros
grep -oE '<filter[^>]*>|<feDropShadow[^>]*>|<feGaussianBlur[^>]*>|<feOffset[^>]*>' "<arquivo>.svg" | head -40
# Retângulos (posição e tamanho dos blocos)
grep -oE '<rect [^>]*>' "<arquivo>.svg" | head -60
```
Posições (`x`, `y`, `width`, `height`) dos `<rect>` dão colunas, cartões, campos e espaçamentos entre eles.

### 1.5. Montar o inventário

Antes de escrever código, liste numa tabela (no rascunho, não em arquivo):

| Elemento | `node-id` | Medida no Figma | Token / componente | Observação |
|----------|-----------|-----------------|--------------------|------------|
| Fundo da sidebar | `201:3` | `#EDF0F2`, 256 px | `bg-<token>` | coluna fixa no desktop |
| Texto da navegação | `201:28` | Inter Medium 14/20, `#475569` | `text-sm` | — |

Todo valor precisa virar **token** ou **componente existente**. Se não houver token:
- valor próximo de um token existente (diferença de 1–2 px, cor quase igual) → use o token e anote a diferença;
- valor novo de verdade → **pergunte** antes de criar token. Não use valor arbitrário do Tailwind (`text-[#E11D48]`, `p-[13px]`).

Se a spec traz medidas (ex.: uma tabela "Medidas extraídas do Figma") e elas diferem do MCP, **não corrija em silêncio**: liste as diferenças e pergunte qual vale antes de implementar. Medidas antigas das specs foram estimadas pelo SVG.

## 2. Implementar

1. **Primitivos primeiro:** use os `Base*` de `@/shared/components`. Se faltar um, ele é criado conforme a UI-01, e não estilizado na tela.
2. **Estrutura:** layout em `shared/layout/`, blocos da tela em `features/{feature}/components/`, página em `views/` (ver `@/rules/frontend-architecture.md`).
3. **Espaçamento pelo pai:** gaps e paddings no container (`flex`/`grid` + `gap`), não margens soltas em cada filho.
4. **Assets:**
   - **Ícones** vêm de `@lucide/vue`. Use o ícone equivalente ao do Figma (compare pelo screenshot), no tamanho e na cor do design. Não baixe o SVG do ícone do Figma.
   - **Logotipo e marca** vêm dos assets já versionados (`BrandLogo`, `frontend/src/shared/assets/brand/`). A camada do logo no Figma é composta por glifos e imagens e não serve como fonte.
   - **Imagens novas** (fotos, ilustrações) vêm da pasta indicada pela spec. Se a spec não tiver o asset, pergunte antes de baixar pelo MCP.
   - **Nunca substitua um asset que falta por placeholder em silêncio.** Pergunte ou deixe um `TODO(design)` explícito informado ao usuário. Nenhuma URL temporária do Figma (`figma.com/api/mcp/asset/...`) pode ficar no código.
5. **Fontes:** as definidas na UI-01 (auto-hospedadas). Confira que carregaram (sem fallback no screenshot).
6. **Estados que o Figma não mostra** (hover, foco, erro, desabilitado, carregando, vazio): siga a UI-01 §8 e a spec da tela. Se nenhuma define, pergunte.
7. **Responsividade:** o Figma é desktop, tema claro. O comportamento abaixo de 1280 px vem da spec (ex.: `AuthSplitLayout` com uma coluna no celular). **Não invente dark mode** nem variações sem design.
8. **Textos de exemplo** (placeholders, dados de demonstração nas stories): sempre fictícios, nunca de uma pessoa real (`@/rules/frontend-architecture.md` §4).

### 2.1. Tailwind 4: cores e cursor

- **Cores:** o Figma usa a paleta do Tailwind 3 (`#DC2626`, `#64748B`...), e o Tailwind 4 redefiniu a paleta em OKLCH (`red-600` virou `#E7000B`). `bg-red-600` e `var(--color-red-600)` **não** reproduzem o Figma. Cor nova é sempre um token `--rs-*` em `style.css`, com o hex exato do Figma (MCP ou `grep -oE 'fill="#[0-9A-Fa-f]{6}"'` no SVG), exposto no `@theme inline`. Nunca use a paleta crua do Tailwind nos componentes, nem para "aproximar" uma cor.
- **Cursor:** o preflight do Tailwind 4 dá `cursor: default` aos botões. O `style.css` devolve o `pointer` a `button` e `[role='button']` habilitados numa regra de `@layer base`, então não repita `cursor-pointer` em cada `<button>`. Elemento clicável que não é botão nem link (item de menu, `role="menuitem"`) declara `cursor-pointer`, e `cursor-not-allowed` quando desabilitado.

## 3. Verificação visual (obrigatória)

1. Suba o frontend (`npm run dev` em `frontend/`, ou via Docker) e abra a rota da tela.
2. Ajuste o viewport para a **largura do frame** (1280 px) e altura igual à do frame.
3. Tire screenshot da implementação e da referência **no mesmo tamanho**. Referência: `get_screenshot` do frame com `maxDimension` igual ao maior lado do frame (o padrão de 1024 reduz a imagem), ou o SVG aberto no navegador. Compare lado a lado, por regiões (cabeçalho, coluna esquerda, formulário, rodapé).
4. Para cada região, confira:

   | Aspecto | Tolerância |
   |---------|------------|
   | Posição e tamanho de blocos | ±2 px |
   | Espaçamentos entre elementos | ±2 px |
   | Cores | exatas (token correspondente) |
   | Tipografia (família, peso, tamanho, altura de linha) | igual ao Figma e à escala da UI-01 |
   | Raios, bordas, sombras | visualmente iguais |
   | Ícones | mesmo ícone, tamanho e cor |
   | Textos | idênticos à spec, caractere por caractere |

5. Liste as diferenças, corrija e repita até a lista ficar vazia ou só com divergências justificadas.
6. Confira também: 375 px (celular) e 768 px (tablet) sem rolagem horizontal; navegação por teclado com foco visível; contraste AA.

## 4. Divergências

- Divergência **intencional** (acessibilidade, token mais próximo, limitação técnica) → registre na UI-01 §9 (ou na spec da tela) e cite no relatório.
- Suspeita de erro no Figma → **não "melhore" o design por conta própria.** Pergunte.
- SVG do plano B diferente do frame atual no Figma → o design mudou depois da exportação. Avise o usuário e siga o Figma.

## 5. Relatório final

Use o bloco abaixo na resposta. A linha **Fonte** é obrigatória: sem o MCP, escreva "plano B", o SVG usado e o motivo.

```markdown
### Fidelidade — <Tela>
- Fonte: Figma MCP, frame <nome> (`node-id` <id>) · ou plano B: <arquivo>.svg (motivo)
- Frame de referência: 1280×1024
- Screenshots comparados: desktop 1280 · tablet 768 · mobile 375
- ✅ Conferido: layout, espaçamentos, cores, tipografia, ícones, textos
- ⚠️ Divergências justificadas: <lista com motivo>
- ❔ Pendências de design: <lista>
```
