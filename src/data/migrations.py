"""Executor pequeno e versionado das migrations do catálogo da aplicação."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from src.data.store import DuckDBStore


class ErroMigration(RuntimeError):
    """Indica que o banco não corresponde ao histórico esperado."""


@dataclass(frozen=True)
class Migration:
    versao: int
    nome: str
    sql: str

    @property
    def checksum(self) -> str:
        return sha256(self.sql.encode("utf-8")).hexdigest()


def _carregar_migrations() -> list[Migration]:
    diretorio = Path(__file__).with_name("migrations")
    migrations = []
    for caminho in sorted(diretorio.glob("[0-9][0-9][0-9][0-9]_*.sql")):
        versao = int(caminho.stem.split("_", 1)[0])
        migrations.append(Migration(versao, caminho.stem, caminho.read_text("utf-8")))
    return migrations


def _colunas(store: DuckDBStore, tabela: str) -> list[str]:
    return [linha[1] for linha in store.fetch_all(f"PRAGMA table_info('{tabela}')")]


def _adotar_legado(store: DuckDBStore, base: Migration) -> bool:
    tabelas = {linha[0] for linha in store.fetch_all(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'app'"
    )}
    existentes = tabelas & {"conversas", "mensagens"}
    if not existentes:
        return False
    if existentes != {"conversas", "mensagens"}:
        raise ErroMigration("O esquema legado de conversas está incompleto.")
    esperado = {
        "conversas": ["id", "titulo", "criada_em", "atualizada_em"],
        "mensagens": ["id", "conversa_id", "papel", "conteudo", "criada_em"],
    }
    if any(_colunas(store, f"app.{t}") != cols for t, cols in esperado.items()):
        raise ErroMigration("O esquema legado de conversas é incompatível.")
    store.execute(
        "INSERT INTO app.schema_migrations VALUES (?, ?, ?, now())",
        (base.versao, base.nome, base.checksum),
    )
    return True


def inicializar_banco(store: DuckDBStore) -> None:
    """Valida o histórico, adota a base legada e aplica versões pendentes."""
    migrations = _carregar_migrations()
    store.execute("CREATE SCHEMA IF NOT EXISTS app")
    store.execute(
        "CREATE TABLE IF NOT EXISTS app.schema_migrations ("
        "versao INTEGER PRIMARY KEY, nome VARCHAR NOT NULL, checksum VARCHAR NOT NULL, "
        "aplicada_em TIMESTAMP NOT NULL)"
    )
    aplicadas = {linha[0]: linha for linha in store.fetch_all(
        "SELECT versao, nome, checksum FROM app.schema_migrations ORDER BY versao"
    )}
    conhecidas = {m.versao: m for m in migrations}
    versoes_aplicadas = sorted(aplicadas)
    prefixo_esperado = [m.versao for m in migrations[: len(versoes_aplicadas)]]
    if versoes_aplicadas != prefixo_esperado:
        raise ErroMigration("O histórico de migrations não é uma sequência válida.")
    for versao, (_, nome, checksum) in aplicadas.items():
        migration = conhecidas.get(versao)
        if not migration or nome != migration.nome or checksum != migration.checksum:
            raise ErroMigration(f"A migration {versao} não corresponde ao código atual.")
    if not aplicadas and _adotar_legado(store, migrations[0]):
        aplicadas[1] = (1, migrations[0].nome, migrations[0].checksum)
    for migration in migrations:
        if migration.versao not in aplicadas:
            store.executar_migration(
                migration.sql, migration.versao, migration.nome, migration.checksum
            )
    essenciais = {
        "app.conversas": ["id", "titulo", "criada_em", "atualizada_em", "provedor_llm"],
        "app.mensagens": ["id", "conversa_id", "papel", "conteudo", "criada_em"],
        "app.importacoes": [
            "id", "conversa_id", "nome_original", "nome_armazenado",
            "caminho_relativo", "tabela_fisica", "tamanho_bytes", "hash_sha256",
            "quantidade_linhas", "quantidade_colunas", "estado", "erro_publico",
            "criada_em", "concluida_em",
        ],
    }
    if any(_colunas(store, tabela) != colunas for tabela, colunas in essenciais.items()):
        raise ErroMigration("A estrutura resultante do banco é incompatível.")
    # Uma execução interrompida nunca é apresentada como tabela disponível.
    store.execute(
        "UPDATE app.importacoes SET estado = 'falhou', "
        "erro_publico = 'A importação foi interrompida. Envie o arquivo novamente.' "
        "WHERE estado IN ('recebida', 'processando')"
    )
