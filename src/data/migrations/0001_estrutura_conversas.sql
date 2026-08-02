CREATE TABLE app.conversas (
    id VARCHAR PRIMARY KEY,
    titulo VARCHAR NOT NULL,
    criada_em TIMESTAMP NOT NULL,
    atualizada_em TIMESTAMP NOT NULL
);
CREATE TABLE app.mensagens (
    id VARCHAR PRIMARY KEY,
    conversa_id VARCHAR NOT NULL,
    papel VARCHAR NOT NULL,
    conteudo VARCHAR NOT NULL,
    criada_em TIMESTAMP NOT NULL
);
CREATE INDEX idx_conversas_atualizacao ON app.conversas(atualizada_em);
CREATE INDEX idx_mensagens_conversa ON app.mensagens(conversa_id, criada_em);
