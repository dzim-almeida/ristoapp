# Hash de senha diferente não quer dizer senha trocada

- **Data:** 2027-01-02
- **Módulo:** auth
- **Spec relacionada:** Auth 25
- **Tipo:** armadilha

## Contexto
O login passou a conferir o Argon2 sem trava e a comparar o `password_hash` depois, para recusar uma senha trocada no meio. Dois logins ao mesmo tempo com um hash de parâmetros antigos: o rehash do primeiro fez o segundo responder `401` à senha certa.

## Aprendizado
O `verify_password` reescreve o hash de quem acertou (rehash transparente). Comparar hashes detecta a troca de senha **e** o rehash, e só uma nova conferência distingue os dois.

## Como aplicar
Quem conferir a senha fora da trava e depois comparar o hash: se ele mudou, soltar a trava, conferir de novo contra o hash atual e travar outra vez (`service._lock_checked_user`). Nunca rodar Argon2 com o usuário travado.
