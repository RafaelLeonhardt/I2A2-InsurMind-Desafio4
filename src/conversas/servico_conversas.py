"""Regras de criação, seleção válida e exclusão de conversas."""
from __future__ import annotations

from src.conversas.modelos import Conversa, Mensagem, ProvedorLLM
from src.data.repositorio_conversas import RepositorioConversas
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.importacoes.servico_importacoes import ServicoImportacoes


TITULO_INICIAL = "Nova conversa"
LIMITE_TITULO = 120


class ServicoConversas:
    def __init__(self, repositorio: RepositorioConversas, importacoes: ServicoImportacoes | None = None):
        self._repositorio = repositorio
        self._importacoes = importacoes
        # Mantém compatibilidade para consumidores fora da composição principal.
        self._repositorio.inicializar()

    def criar(self) -> Conversa:
        return self._repositorio.criar(TITULO_INICIAL)

    def listar(self) -> list[Conversa]:
        return self._repositorio.listar()

    def obter(self, conversa_id: str) -> Conversa | None:
        return self._repositorio.buscar(conversa_id)

    def obter_mensagens(self, conversa_id: str) -> list[Mensagem]:
        return self._repositorio.listar_mensagens(conversa_id)

    def alterar_provedor(self, conversa_id: str, provedor: ProvedorLLM | str) -> Conversa:
        try:
            provedor_validado = ProvedorLLM(provedor)
        except ValueError as erro:
            raise ValueError("Provedor de modelo inválido.") from erro
        conversa = self._repositorio.alterar_provedor(conversa_id, provedor_validado)
        if conversa is None:
            raise LookupError("A conversa não existe mais.")
        return conversa

    def renomear(self, conversa_id: str, titulo: str) -> Conversa:
        """Valida e persiste um novo título para a conversa."""
        titulo_normalizado = titulo.strip()
        if not titulo_normalizado:
            raise ValueError("Informe um título para a conversa.")
        if len(titulo_normalizado) > LIMITE_TITULO:
            raise ValueError(f"O título deve ter no máximo {LIMITE_TITULO} caracteres.")

        conversa = self._repositorio.renomear(conversa_id, titulo_normalizado)
        if conversa is None:
            raise LookupError("A conversa não existe mais.")
        return conversa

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
        if self._importacoes is not None:
            pendencias = self._importacoes.excluir_recursos(conversa_id)
            if pendencias:
                raise OSError("A conversa foi excluída, mas alguns arquivos exigem limpeza.")
        else:
            self._repositorio.excluir(conversa_id)
        return self.garantir_selecao(None)
