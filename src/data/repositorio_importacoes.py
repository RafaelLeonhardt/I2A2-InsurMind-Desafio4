"""Persistência dos metadados de arquivos importados por conversa."""
from __future__ import annotations

from datetime import datetime, timezone
import re

from src.data.store import DuckDBStore
from src.importacoes.modelos import EstadoImportacao, Importacao


_CAMPOS = (
    "id, conversa_id, nome_original, nome_armazenado, caminho_relativo, "
    "tabela_fisica, tamanho_bytes, hash_sha256, quantidade_linhas, "
    "quantidade_colunas, estado, erro_publico, criada_em, concluida_em"
)


def _modelo(linha: tuple) -> Importacao:
    valores = list(linha)
    valores[10] = EstadoImportacao(valores[10])
    return Importacao(*valores)


class RepositorioImportacoes:
    def __init__(self, store: DuckDBStore):
        self._store = store

    def conversa_existe(self, conversa_id: str) -> bool:
        return bool(self._store.fetch_all(
            "SELECT 1 FROM app.conversas WHERE id = ?", (conversa_id,)
        ))

    def criar(self, importacao: Importacao) -> None:
        if not self.conversa_existe(importacao.conversa_id):
            raise LookupError("A conversa não existe mais.")
        self._store.execute(
            f"INSERT INTO app.importacoes ({_CAMPOS}) VALUES "
            "(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                importacao.id, importacao.conversa_id, importacao.nome_original,
                importacao.nome_armazenado, importacao.caminho_relativo,
                importacao.tabela_fisica, importacao.tamanho_bytes,
                importacao.hash_sha256, importacao.quantidade_linhas,
                importacao.quantidade_colunas, importacao.estado.value,
                importacao.erro_publico, importacao.criada_em, importacao.concluida_em,
            ),
        )

    def marcar_processando(self, importacao_id: str) -> None:
        self._store.execute(
            "UPDATE app.importacoes SET estado = 'processando' "
            "WHERE id = ? AND estado = 'recebida'", (importacao_id,)
        )

    def concluir(self, importacao_id: str, linhas: int, colunas: int) -> None:
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        dados = self._store.fetch_all(
            "SELECT conversa_id FROM app.importacoes WHERE id = ?", (importacao_id,)
        )
        if not dados or not self.conversa_existe(dados[0][0]):
            raise LookupError("A conversa não existe mais.")
        self._store.execute_transaction((
            ("UPDATE app.importacoes SET estado = 'concluida', "
             "quantidade_linhas = ?, quantidade_colunas = ?, concluida_em = ? "
             "WHERE id = ? AND estado = 'processando'", (linhas, colunas, agora, importacao_id)),
            ("UPDATE app.conversas SET atualizada_em = ? WHERE id = ?", (agora, dados[0][0])),
        ))

    def falhar(self, importacao_id: str, erro_publico: str) -> None:
        self._store.execute(
            "UPDATE app.importacoes SET estado = 'falhou', erro_publico = ? "
            "WHERE id = ? AND estado <> 'concluida'", (erro_publico, importacao_id)
        )

    def buscar(self, importacao_id: str) -> Importacao | None:
        linhas = self._store.fetch_all(
            f"SELECT {_CAMPOS} FROM app.importacoes WHERE id = ?", (importacao_id,)
        )
        return _modelo(linhas[0]) if linhas else None

    def listar(self, conversa_id: str) -> list[Importacao]:
        linhas = self._store.fetch_all(
            f"SELECT {_CAMPOS} FROM app.importacoes WHERE conversa_id = ? "
            "ORDER BY criada_em DESC, id DESC", (conversa_id,)
        )
        return [_modelo(linha) for linha in linhas]

    def listar_concluidas(self, conversa_id: str) -> list[Importacao]:
        linhas = self._store.fetch_all(
            f"SELECT {_CAMPOS} FROM app.importacoes "
            "WHERE conversa_id = ? AND estado = 'concluida' "
            "ORDER BY criada_em, id", (conversa_id,)
        )
        return [_modelo(linha) for linha in linhas]

    def buscar_da_conversa(
        self, conversa_id: str, importacao_id: str
    ) -> Importacao | None:
        linhas = self._store.fetch_all(
            f"SELECT {_CAMPOS} FROM app.importacoes "
            "WHERE conversa_id = ? AND id = ?", (conversa_id, importacao_id)
        )
        return _modelo(linhas[0]) if linhas else None

    def excluir(self, importacao: Importacao) -> None:
        """Remove tabela e metadados atomicamente, limitados à associação original."""
        if not re.fullmatch(r"[a-z0-9_]+", importacao.tabela_fisica):
            raise ValueError("Identificador de tabela importada inválido.")
        self._store.execute_transaction((
            (f'DROP TABLE IF EXISTS "{importacao.tabela_fisica}"', ()),
            ("DELETE FROM app.importacoes WHERE id = ? AND conversa_id = ?",
             (importacao.id, importacao.conversa_id)),
        ))

    def excluir_metadados_e_conversa(self, conversa_id: str) -> bool:
        if not self.conversa_existe(conversa_id):
            return False
        self._store.execute_transaction((
            ("DELETE FROM app.importacoes WHERE conversa_id = ?", (conversa_id,)),
            ("DELETE FROM app.mensagens WHERE conversa_id = ?", (conversa_id,)),
            ("DELETE FROM app.conversas WHERE id = ?", (conversa_id,)),
        ))
        return True
