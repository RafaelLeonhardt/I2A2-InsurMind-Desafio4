DROP INDEX IF EXISTS app.idx_conversas_atualizacao;
ALTER TABLE app.conversas ADD COLUMN provedor_llm VARCHAR DEFAULT 'openai';
UPDATE app.conversas SET provedor_llm = 'openai' WHERE provedor_llm IS NULL;
ALTER TABLE app.conversas ALTER COLUMN provedor_llm SET NOT NULL;
CREATE INDEX idx_conversas_atualizacao ON app.conversas(atualizada_em);
