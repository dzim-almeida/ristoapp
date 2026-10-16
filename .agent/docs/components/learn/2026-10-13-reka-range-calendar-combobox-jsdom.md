# Reka UI no jsdom: o período só fecha com um dia em destaque, e o combobox precisa de `scrollIntoView`

- **Data:** 2026-10-13
- **Módulo:** components
- **Spec relacionada:** UI-06
- **Tipo:** armadilha

## Contexto
Teste descartável e testes do `BaseDateRangePicker` e do `BaseCombobox` (`reka-ui` 2.10.5).

## Aprendizado
- `RangeCalendar`/`DateRangePicker`: com o início já marcado, um clique só define o fim se houver dia em destaque (`highlightedRange`), que vem do `mouseenter` ou do foco. No navegador o mouse sempre passa antes; no jsdom, o segundo `click` sozinho não fecha o período.
- O slot do calendário entrega `grid[i].rows` e `grid[i].value`; os dias da semana vêm `narrow` ("D", "S") sem `weekday-format="short"`.
- `Combobox`: ao destacar um item a Reka chama `scrollIntoView`, que o jsdom não tem (erro não tratado). Ao abrir, o primeiro item já fica destacado: a seta para baixo vai para o segundo.
- O texto do campo do combobox é da Reka: ela o reescreve com o `display-value` sempre que o valor muda.

## Como aplicar
- Nos testes: `dispatchEvent(new MouseEvent('mouseenter'))` no dia antes do segundo clique; `Element.prototype.scrollIntoView = () => {}` num `beforeAll` dos testes que abrem um combobox.
- No componente, não controle o texto do `ComboboxInput` por `model-value`: use `display-value` e ouça o `update:model-value` do campo para saber o que foi digitado.
