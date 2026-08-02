"""Regras de criação, seleção válida e exclusão de conversas."""
from __future__ import annotations

from src.conversas.modelos import Conversa, Mensagem
from src.data.repositorio_conversas import RepositorioConversas


TITULO_INICIAL = "Nova conversa"


class ServicoConversas:
    def __init__(self, repositorio: RepositorioConversas):
        self._repositorio = repositorio
        self._repositorio.inicializar()

    def criar(self) -> Conversa:
        return self._repositorio.criar(TITULO_INICIAL)

    def listar(self) -> list[Conversa]:
        return self._repositorio.listar()

    def obter(self, conversa_id: str) -> Conversa | None:
        return self._repositorio.buscar(conversa_id)

    def obter_mensagens(self, conversa_id: str) -> list[Mensagem]:
        return self._repositorio.listar_mensagens(conversa_id)

    def garantir_selecao(self, conversa_id: str | None) -> Conversa:
        """Mantém a seleção existente ou escolhe/cria uma conversa válida."""
        if conversa_id:
            conversa = self.obter(conversa_id)
            if conversa:
                return conversa
        conversas = self.listar()
        return conversas[0] if conversas else self.criar()

    def excluir_e_selecionar(self, conversa_id: str) -> Conversa:
        """Exclui a conversa e sempre devolve uma próxima seleção válida."""
        self._repositorio.excluir(conversa_id)
        return self.garantir_selecao(None)
