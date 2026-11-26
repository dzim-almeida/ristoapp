# Reservas de mesa — documento de visão (fictício, só para o cenário 18)

## Objetivo
O restaurante recebe reservas por data e hora, confirma com o cliente e organiza a agenda do salão.

## O que o módulo faz
1. O admin e o garçom cadastram uma reserva: nome do cliente, telefone, data, hora, número de pessoas e observação.
2. A reserva é confirmada por mensagem de WhatsApp enviada ao telefone cadastrado.
3. Quando a reserva tem **pré-pedido** de pratos, o módulo **baixa os insumos do estoque** na hora da confirmação, para reservar a matéria-prima.
4. A agenda do dia lista as reservas por hora, com estado (pendente, confirmada, cancelada, compareceu).
5. A tela de detalhe mostra a reserva, o histórico de mudanças e o pré-pedido.

## Rotas propostas
- `GET /api/v1/reservations`, `GET /api/v1/reservations/{id}`
- `POST /api/v1/reservations`
- `PUT /api/v1/reservations/{id}` para editar a reserva
- `POST /api/v1/reservations/{id}/cancel`

## Detalhes
- O código da reserva tem o formato `RS-0001`, sequencial por empresa.
- A agenda ordena por hora e, em empate, pela ordem de criação.
- A observação aceita até 300 caracteres.
- O cancelamento pede um motivo livre.
- A mensagem de confirmação sai em português, com o nome do restaurante.
- Reservas passadas ficam visíveis por 30 dias.

## Telas
Agenda do dia e detalhe da reserva. O garçom vê a agenda; só o admin cancela e edita.

## Fora do escopo
Pagamento antecipado, lista de espera e integração com plataformas de reserva.
