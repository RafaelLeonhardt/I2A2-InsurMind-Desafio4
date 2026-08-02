CREATE TABLE app.importacoes (
    id VARCHAR PRIMARY KEY,
    conversa_id VARCHAR NOT NULL,
    nome_original VARCHAR NOT NULL,
    nome_armazenado VARCHAR NOT NULL,
    caminho_relativo VARCHAR NOT NULL,
    tabela_fisica VARCHAR NOT NULL UNIQUE,
    tamanho_bytes BIGINT NOT NULL,
    hash_sha256 VARCHAR NOT NULL,
    quantidade_linhas BIGINT,
    quantidade_colunas BIGINT,
    estado VARCHAR NOT NULL CHECK (estado IN ('recebida', 'processando', 'concluida', 'falhou')),
    erro_publico VARCHAR,
    criada_em TIMESTAMP NOT NULL,
    concluida_em TIMESTAMP
);
CREATE INDEX idx_importacoes_conversa ON app.importacoes(conversa_id);
CREATE INDEX idx_importacoes_data ON app.importacoes(conversa_id, criada_em);
