"""Persistência das conversas em tabelas internas do DuckDB.

O esquema ``app`` separa metadados da aplicação das tabelas analíticas que são
criadas a partir de arquivos enviados.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from src.conversas.modelos import Conversa, Mensagem
from src.data.store import DuckDBStore


class RepositorioConversas:
    def __init__(self, store: DuckDBStore):
        self._store = store

    def inicializar(self) -> None:
        """Cria estruturas internas de forma idempotente."""
        self._store.execute("CREATE SCHEMA IF NOT EXISTS app")
        self._store.execute(
            """
            CREATE TABLE IF NOT EXISTS app.conversas (
                id VARCHAR PRIMARY KEY,
                titulo VARCHAR NOT NULL,
                criada_em TIMESTAMP NOT NULL,
                atualizada_em TIMESTAMP NOT NULL
            )
            """
        )
        self._store.execute(
            """
            CREATE TABLE IF NOT EXISTS app.mensagens (
                id VARCHAR PRIMARY KEY,
                conversa_id VARCHAR NOT NULL,
                papel VARCHAR NOT NULL,
                conteudo VARCHAR NOT NULL,
                criada_em TIMESTAMP NOT NULL
            )
            """
        )
        self._store.execute(
            "CREATE INDEX IF NOT EXISTS idx_conversas_atualizacao "
            "ON app.conversas(atualizada_em)"
        )
        self._store.execute(
            "CREATE INDEX IF NOT EXISTS idx_mensagens_conversa "
            "ON app.mensagens(conversa_id, criada_em)"
        )

    def criar(self, titulo: str) -> Conversa:
        # DuckDB armazena os instantes em UTC sem depender do fuso do processo.
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        conversa = Conversa(str(uuid4()), titulo, agora, agora)
        self._store.execute(
            "INSERT INTO app.conversas VALUES (?, ?, ?, ?)",
            (conversa.id, conversa.titulo, conversa.criada_em, conversa.atualizada_em),
        )
        return conversa

    def listar(self) -> list[Conversa]:
        linhas = self._store.fetch_all(
            "SELECT id, titulo, criada_em, atualizada_em FROM app.conversas "
            "ORDER BY atualizada_em DESC, criada_em DESC"
        )
        return [Conversa(*linha) for linha in linhas]

    def buscar(self, conversa_id: str) -> Conversa | None:
        linhas = self._store.fetch_all(
            "SELECT id, titulo, criada_em, atualizada_em "
            "FROM app.conversas WHERE id = ?",
            (conversa_id,),
        )
        return Conversa(*linhas[0]) if linhas else None

    def renomear(self, conversa_id: str, titulo: str) -> Conversa | None:
        """Atualiza o título e a data de ordenação de uma conversa existente."""
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        self._store.execute(
            "UPDATE app.conversas SET titulo = ?, atualizada_em = ? WHERE id = ?",
            (titulo, agora, conversa_id),
        )
        return self.buscar(conversa_id)

    def listar_mensagens(self, conversa_id: str) -> list[Mensagem]:
        linhas = self._store.fetch_all(
            "SELECT id, conversa_id, papel, conteudo, criada_em "
            "FROM app.mensagens WHERE conversa_id = ? "
            "ORDER BY criada_em, id",
            (conversa_id,),
        )
        return [Mensagem(*linha) for linha in linhas]

    def excluir(self, conversa_id: str) -> bool:
        """Exclui histórico e conversa na mesma transação."""
        if self.buscar(conversa_id) is None:
            return False
        self._store.execute_transaction(
            (
                ("DELETE FROM app.mensagens WHERE conversa_id = ?", (conversa_id,)),
                ("DELETE FROM app.conversas WHERE id = ?", (conversa_id,)),
            )
        )
        return True
