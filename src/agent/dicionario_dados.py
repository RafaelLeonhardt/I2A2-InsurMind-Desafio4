"""Dicionário semântico das colunas de NF-e disponível para todo agente.

O catálogo de uma conversa continua contendo somente arquivos importados pelo
usuário. Este módulo fornece conhecimento estático sobre as colunas conhecidas,
sem criar tabelas no DuckDB nem duplicar dados entre conversas.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Final, Mapping
import re
import unicodedata


@dataclass(frozen=True)
class CampoDicionario:
    """Significado e regras analíticas de uma coluna conhecida."""

    entidades: str
    tipo_semantico: str
    descricao: str
    regra_sql: str
    cuidados: str


def _campo(
    entidades: str,
    tipo_semantico: str,
    descricao: str,
    regra_sql: str,
    cuidados: str,
) -> CampoDicionario:
    return CampoDicionario(
        entidades, tipo_semantico, descricao, regra_sql, cuidados
    )


_CAMPOS = {
    "CHAVE DE ACESSO": _campo(
        "cabeçalho e itens", "identificador textual",
        "Chave de 44 dígitos que identifica a NF-e no cabeçalho e referencia a nota nos itens.",
        'Use COUNT(DISTINCT "CHAVE DE ACESSO") para contar notas e igualdade dessa coluna nas junções.',
        "É única no cabeçalho e repetida nos itens. Nunca junte por período, NÚMERO, SÉRIE ou posição.",
    ),
    "MODELO": _campo(
        "cabeçalho e itens", "categoria codificada",
        "Modelo do documento fiscal acompanhado de sua descrição.",
        "Compare a categoria completa ou extraia o código antes de ' - '.",
        "Não some. Nos arquivos observados aparece o modelo 55, mas novos arquivos podem variar.",
    ),
    "SÉRIE": _campo(
        "cabeçalho e itens", "identificador numérico",
        "Série da numeração da NF-e definida pelo emitente.",
        "Trate como dimensão e converta para texto somente para exibir ou concatenar.",
        "Não some nem use isoladamente como chave; pode se repetir entre emitentes e modelos.",
    ),
    "NÚMERO": _campo(
        "cabeçalho e itens", "identificador numérico",
        "Número da NF-e dentro da série e do emitente.",
        "Trate como dimensão; para identificar ou juntar uma nota, use CHAVE DE ACESSO.",
        "Não é globalmente único e pode se repetir entre séries, modelos e emitentes.",
    ),
    "NATUREZA DA OPERAÇÃO": _campo(
        "cabeçalho e itens", "categoria textual livre",
        "Descrição declarada da natureza ou finalidade da operação fiscal.",
        "Normalize caixa e espaços apenas ao agrupar textos equivalentes e preserve o original na resposta.",
        "Há variações de grafia, abreviação, acentuação e caixa.",
    ),
    "DATA EMISSÃO": _campo(
        "cabeçalho e itens", "data e hora textual",
        "Data e hora de emissão da NF-e.",
        'Use COALESCE(TRY_STRPTIME(CAST("DATA EMISSÃO" AS VARCHAR), \'%Y-%m-%d %H:%M:%S\'), TRY_STRPTIME(CAST("DATA EMISSÃO" AS VARCHAR), \'%d/%m/%Y %H:%M:%S\')).',
        "2024 usa AAAA-MM-DD HH:MM:SS e 2025 usa DD/MM/AAAA HH:MM:SS; converta antes de ordenar ou agrupar.",
    ),
    "EVENTO MAIS RECENTE": _campo(
        "cabeçalho", "categoria textual",
        "Evento fiscal mais recente registrado para a NF-e.",
        "Agrupe ou filtre pelo texto completo.",
        "Os arquivos observados mostram apenas Autorização de Uso; a coluna não é um histórico completo.",
    ),
    "DATA/HORA EVENTO MAIS RECENTE": _campo(
        "cabeçalho", "data e hora textual",
        "Data e hora do evento fiscal mais recente informado.",
        'Use COALESCE(TRY_STRPTIME(CAST("DATA/HORA EVENTO MAIS RECENTE" AS VARCHAR), \'%Y-%m-%d %H:%M:%S\'), TRY_STRPTIME(CAST("DATA/HORA EVENTO MAIS RECENTE" AS VARCHAR), \'%d/%m/%Y %H:%M:%S\')).',
        "Os períodos usam formatos distintos. Não confunda o horário do evento com o da emissão.",
    ),
    "CPF/CNPJ Emitente": _campo(
        "cabeçalho e itens", "identificador textual",
        "CPF ou CNPJ declarado do emitente.",
        'Use CAST("CPF/CNPJ Emitente" AS VARCHAR) e associe à RAZÃO SOCIAL EMITENTE quando necessário.',
        "Pode conter CPF mascarado. Não converta para número nem tente desmascarar.",
    ),
    "RAZÃO SOCIAL EMITENTE": _campo(
        "cabeçalho e itens", "categoria textual",
        "Nome ou razão social declarada do emitente.",
        "Para identificação robusta, agrupe junto com CPF/CNPJ Emitente.",
        "Grafias podem variar e nomes podem não ser exclusivos; não use sozinho como chave.",
    ),
    "INSCRIÇÃO ESTADUAL EMITENTE": _campo(
        "cabeçalho e itens", "identificador",
        "Inscrição estadual declarada do emitente.",
        'Trate como texto: CAST("INSCRIÇÃO ESTADUAL EMITENTE" AS VARCHAR).',
        "Pode haver o sentinela -1 e zeros à esquerda podem não ter sido preservados.",
    ),
    "UF EMITENTE": _campo(
        "cabeçalho e itens", "categoria geográfica",
        "Sigla da unidade federativa do emitente.",
        "Agrupe ou filtre pela sigla e combine com MUNICÍPIO EMITENTE quando necessário.",
        "Não confunda com UF DESTINATÁRIO.",
    ),
    "MUNICÍPIO EMITENTE": _campo(
        "cabeçalho e itens", "categoria geográfica textual",
        "Município declarado do emitente.",
        "Combine com UF EMITENTE para reduzir ambiguidades entre municípios homônimos.",
        "Pode conter variações de caixa, acentuação e grafia.",
    ),
    "CNPJ DESTINATÁRIO": _campo(
        "cabeçalho e itens", "identificador",
        "CNPJ declarado do destinatário.",
        'Trate como dimensão e use CAST("CNPJ DESTINATÁRIO" AS VARCHAR) para exibir.',
        "A leitura numérica pode remover zeros à esquerda; não os reconstrua sem regra confirmada.",
    ),
    "NOME DESTINATÁRIO": _campo(
        "cabeçalho e itens", "categoria textual",
        "Nome ou razão social declarada do destinatário.",
        "Para identificação robusta, agrupe junto com CNPJ DESTINATÁRIO.",
        "Nomes podem variar ou se repetir; não use sozinho como chave.",
    ),
    "UF DESTINATÁRIO": _campo(
        "cabeçalho e itens", "categoria geográfica",
        "Sigla da unidade federativa do destinatário.",
        "Agrupe ou filtre pela sigla e avalie exterior junto com DESTINO DA OPERAÇÃO.",
        "Não confunda com UF EMITENTE.",
    ),
    "INDICADOR IE DESTINATÁRIO": _campo(
        "cabeçalho e itens", "categoria fiscal",
        "Condição do destinatário: contribuinte de ICMS, isento ou não contribuinte.",
        "Filtre pela categoria textual completa.",
        "É uma classificação, não o número da inscrição estadual.",
    ),
    "DESTINO DA OPERAÇÃO": _campo(
        "cabeçalho e itens", "categoria codificada",
        "Classifica a operação como interna, interestadual ou com exterior.",
        "Agrupe pela categoria completa ou extraia o código antes de ' - '.",
        "2024 contém interna e interestadual; 2025 também contém exterior.",
    ),
    "CONSUMIDOR FINAL": _campo(
        "cabeçalho e itens", "categoria binária codificada",
        "Indica 1 para consumidor final e 0 para operação normal.",
        "Compare o prefixo 0 ou 1, ou a categoria textual completa.",
        "Não interprete 0 como ausência ou valor nulo.",
    ),
    "PRESENÇA DO COMPRADOR": _campo(
        "cabeçalho e itens", "categoria codificada",
        "Modalidade de presença do comprador na operação.",
        "Agrupe pela categoria completa ou extraia o código antes de ' - '.",
        "Em 2025 há 5 - NÃO INFORMADO; não o trate como operação não presencial.",
    ),
    "VALOR NOTA FISCAL": _campo(
        "cabeçalho", "medida monetária",
        "Valor total declarado da NF-e, em reais.",
        'Use TRY_CAST(REPLACE(CAST("VALOR NOTA FISCAL" AS VARCHAR), \',\', \'.\') AS DECIMAL(18,2)).',
        "2024 é numérico e 2025 usa vírgula decimal. Após juntar itens, não multiplique o valor da nota.",
    ),
    "NÚMERO PRODUTO": _campo(
        "itens", "identificador de posição",
        "Número sequencial do item dentro da NF-e.",
        "Use em conjunto com CHAVE DE ACESSO para distinguir um item.",
        "Não some nem use isoladamente; a numeração reinicia em cada nota.",
    ),
    "DESCRIÇÃO DO PRODUTO/SERVIÇO": _campo(
        "itens", "categoria textual livre",
        "Descrição declarada do produto ou serviço.",
        "Para busca, considere UPPER, TRIM ou expressão regular e apresente o texto original.",
        "Abreviações e variações não garantem que descrições semelhantes sejam o mesmo produto.",
    ),
    "CÓDIGO NCM/SH": _campo(
        "itens", "código fiscal",
        "Código NCM/SH de classificação da mercadoria.",
        'Preserve oito posições com LPAD(CAST("CÓDIGO NCM/SH" AS VARCHAR), 8, \'0\').',
        "Não some. A leitura numérica remove zeros à esquerda; avalie junto com a descrição NCM.",
    ),
    "NCM/SH (TIPO DE PRODUTO)": _campo(
        "itens", "categoria fiscal textual",
        "Descrição associada ao código NCM/SH.",
        "Associe ao CÓDIGO NCM/SH e trate nulos explicitamente com COALESCE.",
        "Há valores ausentes; não infira a classificação apenas pelo nome livre do produto.",
    ),
    "CFOP": _campo(
        "itens", "código fiscal",
        "Código Fiscal de Operações e Prestações do item.",
        'Trate como código: LPAD(CAST("CFOP" AS VARCHAR), 4, \'0\').',
        "Não some nem invente a descrição detalhada, que não está nos arquivos.",
    ),
    "QUANTIDADE": _campo(
        "itens", "medida quantitativa",
        "Quantidade comercial na UNIDADE da mesma linha.",
        'Use TRY_CAST(REPLACE(CAST("QUANTIDADE" AS VARCHAR), \',\', \'.\') AS DECIMAL(18,4)).',
        "2024 é numérico e 2025 usa vírgula decimal. Não some unidades incompatíveis.",
    ),
    "UNIDADE": _campo(
        "itens", "unidade de medida textual",
        "Unidade comercial usada para expressar QUANTIDADE.",
        "Agrupe por UNIDADE junto com somas de QUANTIDADE e trate nulos explicitamente.",
        "Há abreviações variadas e valores ausentes em 2025; grafias distintas podem não ser equivalentes.",
    ),
    "VALOR UNITÁRIO": _campo(
        "itens", "medida monetária unitária",
        "Preço unitário do item, em reais por unidade comercial.",
        'Use TRY_CAST(REPLACE(CAST("VALOR UNITÁRIO" AS VARCHAR), \',\', \'.\') AS DECIMAL(18,4)).',
        "2024 é numérico e 2025 usa vírgula decimal; compare apenas produto e unidade compatíveis.",
    ),
    "VALOR TOTAL": _campo(
        "itens", "medida monetária",
        "Valor total declarado da linha do item, em reais.",
        'Use TRY_CAST(REPLACE(CAST("VALOR TOTAL" AS VARCHAR), \',\', \'.\') AS DECIMAL(18,2)).',
        "2024 é numérico e 2025 usa vírgula decimal; arredondamentos podem diferir de quantidade vezes unitário.",
    ),
}

DICIONARIO_DADOS_NFE: Final[Mapping[str, CampoDicionario]] = MappingProxyType(
    _CAMPOS
)


def _normalizar(texto: str) -> str:
    sem_acentos = "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(caractere)
    )
    return re.sub(r"\s+", " ", sem_acentos).strip().casefold()


def buscar_campos(termos: str) -> list[tuple[str, CampoDicionario]]:
    """Busca colunas por nome, entidade, tipo ou conteúdo descritivo."""
    procurados = [_normalizar(item) for item in termos.split(",") if item.strip()]
    if not procurados:
        return list(DICIONARIO_DADOS_NFE.items())
    nomes_normalizados = {
        _normalizar(nome): (nome, campo)
        for nome, campo in DICIONARIO_DADOS_NFE.items()
    }
    encontrados: list[tuple[str, CampoDicionario]] = []
    nomes_encontrados: set[str] = set()
    for termo in procurados:
        exato = nomes_normalizados.get(termo)
        candidatos = [exato] if exato is not None else [
            (nome, campo)
            for nome, campo in DICIONARIO_DADOS_NFE.items()
            if termo in _normalizar(" ".join((
                nome, campo.entidades, campo.tipo_semantico, campo.descricao,
                campo.regra_sql, campo.cuidados,
            )))
        ]
        for nome, campo in candidatos:
            if nome not in nomes_encontrados:
                encontrados.append((nome, campo))
                nomes_encontrados.add(nome)
    return encontrados
