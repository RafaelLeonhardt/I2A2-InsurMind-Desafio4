"""Persistência das conversas em tabelas internas do DuckDB.

O esquema ``app`` separa metadados da aplicação das tabelas analíticas que são
criadas a partir de arquivos enviados.
"""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from src.conversas.modelos import Conversa, Mensagem, ProvedorLLM
from src.data.store import DuckDBStore


class RepositorioConversas:
    def __init__(self, store: DuckDBStore):
        self._store = store

    def inicializar(self) -> None:
        """Compatibilidade: delega a evolução ao executor central de migrations."""
        from src.data.migrations import inicializar_banco
        inicializar_banco(self._store)

    def criar(self, titulo: str) -> Conversa:
        # DuckDB armazena os instantes em UTC sem depender do fuso do processo.
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        conversa = Conversa(str(uuid4()), titulo, agora, agora, ProvedorLLM.OPENAI)
        self._store.execute(
            "INSERT INTO app.conversas "
            "(id, titulo, criada_em, atualizada_em, provedor_llm) VALUES (?, ?, ?, ?, ?)",
            (conversa.id, conversa.titulo, conversa.criada_em,
             conversa.atualizada_em, conversa.provedor_llm.value),
        )
        return conversa

    def listar(self) -> list[Conversa]:
        linhas = self._store.fetch_all(
            "SELECT id, titulo, criada_em, atualizada_em, provedor_llm FROM app.conversas "
            "ORDER BY atualizada_em DESC, criada_em DESC"
        )
        return [self._conversa(linha) for linha in linhas]

    def buscar(self, conversa_id: str) -> Conversa | None:
        linhas = self._store.fetch_all(
            "SELECT id, titulo, criada_em, atualizada_em, provedor_llm "
            "FROM app.conversas WHERE id = ?",
            (conversa_id,),
        )
        return self._conversa(linhas[0]) if linhas else None

    @staticmethod
    def _conversa(linha: tuple) -> Conversa:
        return Conversa(*linha[:4], ProvedorLLM(linha[4]))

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

    def adicionar_mensagem(self, conversa_id: str, papel: str, conteudo: str) -> Mensagem:
        if papel not in {"usuario", "assistente"}:
            raise ValueError("Papel de mensagem inválido.")
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        mensagem = Mensagem(str(uuid4()), conversa_id, papel, conteudo, agora)
        if self.buscar(conversa_id) is None:
            raise LookupError("A conversa não existe mais.")
        self._store.execute_transaction((
            ("INSERT INTO app.mensagens "
             "(id, conversa_id, papel, conteudo, criada_em) VALUES (?, ?, ?, ?, ?)",
             (mensagem.id, conversa_id, papel, conteudo, agora)),
            ("UPDATE app.conversas SET atualizada_em = ? WHERE id = ?",
             (agora, conversa_id)),
        ))
        return mensagem

    def alterar_provedor(self, conversa_id: str, provedor: ProvedorLLM) -> Conversa | None:
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        self._store.execute(
            "UPDATE app.conversas SET provedor_llm = ?, atualizada_em = ? WHERE id = ?",
            (provedor.value, agora, conversa_id),
        )
        return self.buscar(conversa_id)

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
