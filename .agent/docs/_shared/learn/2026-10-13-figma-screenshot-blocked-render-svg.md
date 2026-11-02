# Sessão na nuvem: imagem do Figma MCP bloqueada pelo proxy; renderizar o SVG versionado

- **Data:** 2026-10-13
- **Módulo:** _shared
- **Spec relacionada:** planejamento do `transactions` (leitura das telas)
- **Tipo:** ambiente

## Contexto
Numa sessão do Claude Code na nuvem, o `get_screenshot` do Figma MCP devolveu a URL da imagem, mas o `curl` para `www.figma.com` falhou com `CONNECT tunnel failed, response 403`: o proxy de saída do ambiente recusa esse host. Os SVGs de `docs/{module}/figma/` também não ajudam lidos como texto, porque o Figma exporta os textos como caminhos (nenhum `<text>`).

## Aprendizado
O Chromium pré-instalado renderiza o SVG versionado para PNG, e o PNG pode ser lido como imagem. O conteúdo é o mesmo do frame, desde que o SVG esteja atualizado.

## Como aplicar
Se o download do Figma for recusado, renderize o SVG para o scratchpad e leia o PNG:

```bash
/opt/pw-browsers/chromium*/chrome-linux/chrome --headless --no-sandbox --disable-gpu \
  --screenshot="<scratchpad>/tela.png" --window-size=1280,1400 "file://$PWD/<Frame>.svg"
```

Ajuste a altura da janela à do frame (atributo `height` do SVG). Para tokens e medidas exatas, o `get_design_context` continua sendo a fonte (skill `design`); o SVG renderizado serve para entender a tela.

**Atualização (2026-10-29, planejamento do `production`):** nome de arquivo com `#` (ex.: `Ordem de Produção #OP-2026-084 - RistoApp.svg`) quebra a URL `file://`: o Chromium lê o `#` como âncora e mostra `ERR_FILE_NOT_FOUND`, gravando um PNG com a página de erro. Copie o SVG para o scratchpad com um nome sem `#` e renderize a cópia.
