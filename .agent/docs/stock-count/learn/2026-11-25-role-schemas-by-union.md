# Campo omitido por papel ou modalidade: dois schemas e `response_model=A | B`

- **Data:** 2026-11-25
- **Módulo:** stock-count
- **Spec relacionada:** Stock-Count 05 (contagem cega) e 06 (resultado do estoquista)
- **Tipo:** padrão validado

## Contexto
A contagem cega não pode trazer o campo `expected`, e o estoquista não pode receber nenhum campo de valor. O teste percorre o JSON inteiro e exige que a chave não exista (não basta `null`).

## Aprendizado
O serviço monta a instância do schema certo (`ItemOpenOut` ou `ItemOut`; `ResultItemOut` ou `ResultItemReadOut`), e a rota declara `response_model=SuccessResponse[A | B]` (ou `PaginatedResponse[A | B]`) com o schema maior primeiro. O Pydantic escolhe pelo tipo exato da instância e serializa só os campos dela.

## Como aplicar
Para esconder um campo por papel ou por estado, crie o schema sem o campo e herde o completo dele; nunca use `exclude` nem `None` para esconder. Teste com uma função que junta todas as chaves do JSON (`keys_of`) e confira a ausência.
