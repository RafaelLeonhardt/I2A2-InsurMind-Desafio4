"""Coordena validação, armazenamento e compensação de importações CSV."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Protocol
from uuid import UUID, uuid4
from zipfile import BadZipFile, ZipFile

from src.config import MAX_CSV_UPLOAD_BYTES, PROCESSED_DATA_DIR, RAW_DATA_DIR
from src.data.ingest import ErroCSV, ler_csv_individual, nome_tabela_importacao
from src.data.repositorio_importacoes import RepositorioImportacoes
from src.data.store import DuckDBStore
from src.importacoes.chave_acesso import (
    COLUNA_CHAVE_ACESSO,
    normalizar_chave_acesso,
)
from src.importacoes.modelos import EstadoImportacao, Importacao, ResultadoImportacao


class ArquivoEnviado(Protocol):
    name: str
    def getvalue(self) -> bytes: ...


@dataclass(frozen=True)
class _CSVDoZip:
    """Adapta um membro do ZIP ao mesmo contrato de um CSV enviado diretamente."""

    name: str
    conteudo: bytes

    def getvalue(self) -> bytes:
        return self.conteudo


class ServicoImportacoes:
    def __init__(
        self, repositorio: RepositorioImportacoes, store: DuckDBStore,
        raw_dir: Path = RAW_DATA_DIR, processed_dir: Path = PROCESSED_DATA_DIR,
        limite_bytes: int = MAX_CSV_UPLOAD_BYTES,
    ):
        self._repositorio = repositorio
        self._store = store
        self._raw_dir = raw_dir.resolve()
        self._processed_dir = processed_dir.resolve()
        self._limite_bytes = limite_bytes

    @staticmethod
    def _segmento_uuid(valor: str) -> str:
        return str(UUID(valor))

    @staticmethod
    def _garantir_contencao(caminho: Path, raiz: Path) -> Path:
        resolvido = caminho.resolve()
        if not resolvido.is_relative_to(raiz):
            raise ValueError("Caminho de armazenamento inválido.")
        return resolvido

    def _validar_entrada(self, nome: str, conteudo: bytes) -> None:
        if not nome or Path(nome).suffix.lower() != ".csv":
            raise ErroCSV("Selecione um arquivo com extensão .csv.")
        if len(conteudo) > self._limite_bytes:
            raise ErroCSV(self._mensagem_limite_excedido())

    def _mensagem_limite_excedido(self) -> str:
        if self._limite_bytes >= 1024**3 and self._limite_bytes % 1024**3 == 0:
            limite = f"{self._limite_bytes // 1024**3} GB"
        else:
            limite = f"{self._limite_bytes // 1024**2} MB"
        return f"O arquivo excede o limite de {limite}."

    def importar(self, conversa_id: str, arquivo: ArquivoEnviado) -> ResultadoImportacao:
        """Processa um arquivo como unidade independente e compensável."""
        nome = Path(arquivo.name).name
        if not self._repositorio.conversa_existe(conversa_id):
            return ResultadoImportacao(nome, None, "A conversa não existe mais.")
        conteudo = arquivo.getvalue()
        try:
            self._validar_entrada(nome, conteudo)
        except ErroCSV as erro:
            return ResultadoImportacao(nome, None, str(erro))

        importacao_id = str(uuid4())
        conversa_segura = self._segmento_uuid(conversa_id)
        importacao_segura = self._segmento_uuid(importacao_id)
        nome_armazenado = "arquivo.csv"
        relativo = Path(conversa_segura) / importacao_segura / nome_armazenado
        destino = self._garantir_contencao(self._raw_dir / relativo, self._raw_dir)
        temporario = destino.with_suffix(".csv.tmp")
        tabela = nome_tabela_importacao(conversa_id, importacao_id, nome)
        parquet = self._garantir_contencao(
            self._processed_dir / conversa_segura / f"{importacao_segura}.parquet",
            self._processed_dir,
        )
        agora = datetime.now(timezone.utc).replace(tzinfo=None)
        registro = Importacao(
            importacao_id, conversa_id, nome, nome_armazenado,
            relativo.as_posix(), tabela, len(conteudo), sha256(conteudo).hexdigest(),
            None, None, EstadoImportacao.RECEBIDA, None, agora, None,
        )
        criado = False
        try:
            self._repositorio.criar(registro)
            criado = True
            self._repositorio.marcar_processando(importacao_id)
            dataframe = ler_csv_individual(conteudo)
            chave_acesso = normalizar_chave_acesso(dataframe)
            if chave_acesso is not None:
                dataframe = chave_acesso.dataframe
            destino.parent.mkdir(parents=True, exist_ok=True)
            temporario.write_bytes(conteudo)
            temporario.replace(destino)
            if not self._repositorio.conversa_existe(conversa_id):
                raise LookupError("A conversa não existe mais.")
            self._store.criar_tabela_importada(
                tabela,
                dataframe,
                parquet,
                coluna_indexada=(
                    COLUNA_CHAVE_ACESSO if chave_acesso is not None else None
                ),
                indice_unico=(
                    chave_acesso.chave_unica if chave_acesso is not None else False
                ),
            )
            self._repositorio.concluir(importacao_id, len(dataframe), len(dataframe.columns))
            concluida = self._repositorio.buscar(importacao_id)
            return ResultadoImportacao(nome, concluida, None)
        except (ErroCSV, LookupError) as erro:
            mensagem = str(erro)
        except Exception:
            mensagem = "Não foi possível armazenar e importar este arquivo."
        self._store.remover_tabela(tabela)
        temporario.unlink(missing_ok=True)
        destino.unlink(missing_ok=True)
        parquet.unlink(missing_ok=True)
        if criado:
            self._repositorio.falhar(importacao_id, mensagem)
        return ResultadoImportacao(nome, None, mensagem)

    def importar_lote(
        self, conversa_id: str, arquivos: list[ArquivoEnviado]
    ) -> list[ResultadoImportacao]:
        resultados: list[ResultadoImportacao] = []
        for arquivo in arquivos:
            if Path(arquivo.name).suffix.lower() == ".zip":
                resultados.extend(self._importar_zip(conversa_id, arquivo.getvalue()))
            else:
                resultados.append(self.importar(conversa_id, arquivo))
        return resultados

    def _importar_zip(
        self, conversa_id: str, conteudo: bytes
    ) -> list[ResultadoImportacao]:
        """Expande somente CSVs em memória; o contêiner ZIP nunca é catalogado."""
        try:
            with ZipFile(BytesIO(conteudo)) as zip_file:
                membros = [
                    membro for membro in zip_file.infolist()
                    if not membro.is_dir()
                    and Path(membro.filename).suffix.lower() == ".csv"
                ]
                if not membros:
                    return [ResultadoImportacao(
                        "Arquivos do ZIP", None,
                        "O arquivo ZIP não contém nenhum arquivo CSV.",
                    )]

                resultados = []
                for membro in membros:
                    nome_csv = Path(membro.filename).name
                    if membro.file_size > self._limite_bytes:
                        resultados.append(ResultadoImportacao(
                            nome_csv, None, self._mensagem_limite_excedido()
                        ))
                        continue
                    # A leitura limitada evita descompactar integralmente um membro
                    # cujo tamanho real divirja do declarado no diretório do ZIP.
                    try:
                        with zip_file.open(membro) as origem:
                            dados = origem.read(self._limite_bytes + 1)
                    except (BadZipFile, OSError, RuntimeError):
                        resultados.append(ResultadoImportacao(
                            nome_csv, None,
                            "Não foi possível ler este CSV dentro do ZIP.",
                        ))
                        continue
                    resultados.append(
                        self.importar(conversa_id, _CSVDoZip(nome_csv, dados))
                    )
                return resultados
        except (BadZipFile, OSError, RuntimeError):
            return [ResultadoImportacao(
                "Arquivos do ZIP", None,
                "Não foi possível abrir o arquivo ZIP.",
            )]

    def listar(self, conversa_id: str) -> list[Importacao]:
        if not self._repositorio.conversa_existe(conversa_id):
            return []
        return self._repositorio.listar(conversa_id)

    def excluir(self, conversa_id: str, importacao_id: str) -> None:
        """Exclui uma importação somente quando ela pertence à conversa informada."""
        item = self._repositorio.buscar_da_conversa(conversa_id, importacao_id)
        if item is None:
            raise LookupError("O arquivo não existe mais nesta conversa.")
        original = self._garantir_contencao(
            self._raw_dir / item.caminho_relativo, self._raw_dir
        )
        parquet = self._garantir_contencao(
            self._processed_dir / self._segmento_uuid(conversa_id)
            / f"{self._segmento_uuid(item.id)}.parquet", self._processed_dir
        )
        self._repositorio.excluir(item)
        pendencias = []
        for caminho in (original, parquet):
            try:
                caminho.unlink(missing_ok=True)
            except OSError:
                pendencias.append(caminho.name)
        try:
            original.parent.rmdir()
        except OSError:
            pass
        if pendencias:
            raise OSError("O arquivo foi excluído, mas a limpeza local ficou incompleta.")

    def excluir_recursos(self, conversa_id: str) -> list[str]:
        """Remove catálogo/banco e limpa artefatos controlados; devolve pendências."""
        importacoes = self._repositorio.listar(conversa_id)
        for item in importacoes:
            self._store.remover_tabela(item.tabela_fisica)
        self._repositorio.excluir_metadados_e_conversa(conversa_id)
        pendencias = []
        for item in importacoes:
            try:
                original = self._garantir_contencao(
                    self._raw_dir / item.caminho_relativo, self._raw_dir
                )
                original.unlink(missing_ok=True)
                original.parent.rmdir()
                parquet = self._garantir_contencao(
                    self._processed_dir / self._segmento_uuid(conversa_id)
                    / f"{self._segmento_uuid(item.id)}.parquet", self._processed_dir
                )
                parquet.unlink(missing_ok=True)
            except OSError:
                pendencias.append(item.nome_original)
        return pendencias
