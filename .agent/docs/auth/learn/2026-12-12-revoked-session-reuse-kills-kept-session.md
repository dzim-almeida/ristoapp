# Encerrar sessões marcando `revoked_at` derruba a sessão que devia ficar

- **Data:** 2026-12-12
- **Módulo:** auth
- **Spec relacionada:** Auth 18, Auth 19
- **Tipo:** armadilha

## Contexto
A Auth 18 revogava as outras sessões ao trocar a senha logado (`revoked_at`), mantendo a do cookie. Os testes passaram. Na verificação no navegador, o outro aparelho renovou depois de 30 s e a sessão que devia ficar caiu junto.

## Aprendizado
O `refresh` de um token já revogado, passado o prazo de 30 s, é tratado como roubo (Spec 06): `refresh_token_reuse_detected` revoga **todas** as sessões do usuário. Só escapa quem perdeu o acesso (`get_session_context` nulo). Trocar a senha não tira o acesso, então o outro aparelho dispara o alarme.

## Como aplicar
Para encerrar sessões de quem continua com acesso (troca de senha, recuperação), **apague** as linhas de `refresh_tokens` (`delete_user_tokens_except`): o token vira "desconhecido" (`SESSION_INVALID`), sem alarme. Teste com o outro aparelho renovando e confira que a sessão mantida segue viva; o teste unitário de `revoked_at` não vê isso.

> **Atualização (2027-01-02, Auth 24):** vale para **todo** encerramento de propósito, não só de quem continua com acesso: quem perde o acesso pode recuperá-lo (reativação, primeiro acesso refeito) e o aparelho antigo volta. Desativar, nova senha provisória, primeiro acesso, reuso detectado e acesso encerrado no `refresh` apagam. `revoked_at` fica só para o token trocado na rotação, o do cookie substituído no login e o do logout. Num teste, “a sessão não foi tocada” precisa conferir que a linha **existe**: `revoked_at IS NULL` também é verdade para uma linha apagada.
