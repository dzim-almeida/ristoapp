# Runbook — dono do restaurante em produção

Consultas **para uma pessoa executar**. O agente não roda nada disto em produção (`AGENT.md` §6.3). Contexto: [ADR-002](./adr/ADR-002-DONO-DO-RESTAURANTE.md).

## 1. Antes do deploy: donos já rebaixados ou desativados (só leitura)

O vínculo do dono nasceu na mesma transação da empresa, com o mesmo `created_at`. Esta consulta lista os que já não são admin ativo, sinal possível do problema que a ADR-002 corrige:

```sql
SELECT c.id AS company_id, c.trade_name, m.id AS member_id, m.user_id, m.role, m.is_active, m.updated_at
FROM companies c
JOIN company_members m ON m.company_id = c.id AND m.created_at = c.created_at
WHERE m.role <> 'admin' OR NOT m.is_active
ORDER BY m.updated_at DESC;
```

## 2. Depois do deploy: empresas sem dono (só leitura)

```sql
SELECT c.id AS company_id, c.trade_name, c.created_at,
       (SELECT count(*) FROM company_members m
         WHERE m.company_id = c.id AND m.role = 'admin' AND m.is_active) AS active_admins
FROM companies c
WHERE NOT EXISTS (SELECT 1 FROM company_members m WHERE m.company_id = c.id AND m.is_owner)
ORDER BY c.created_at;
```

Enquanto a empresa está nesta lista, ninguém cadastra, promove nem altera admin nela.

## 3. Marcar o dono (escrita, depois de confirmar com o restaurante por um canal conhecido)

Confirme a identidade fora do sistema: quem pede pode ser justamente quem tomou a conta. O vínculo precisa ser de admin ativo, senão a constraint recusa.

```sql
BEGIN;
UPDATE company_members
SET role = 'admin', is_active = true, is_owner = true, updated_at = now()
WHERE id = '<member_id>' AND company_id = '<company_id>';
-- Confira: exatamente 1 linha. Qualquer outro número: ROLLBACK.
COMMIT;
```

Se a conta do dono estiver com senha provisória emitida por outra pessoa, ele deve entrar por "Esqueci minha senha" antes de qualquer outra ação.
