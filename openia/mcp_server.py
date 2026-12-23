"""Servidor MCP do Openia (stdio): imagem pelo OpenRouter para agentes.

Só ``gerar_imagem`` gasta, e o servidor não confia no agente para segurar o
gasto: a chave precisa ter um limite no OpenRouter (o teto que vale mesmo com um
agente em laço), o custo estimado precisa caber no que resta dele e no valor que
a pessoa viu ao aprovar, e nenhum pedido é repetido sozinho. Pedir a aprovação é
papel do cliente MCP. Sem conseguir conferir limite ou preço, nada é gerado.

A chave vem do ambiente ou do Openia (``config.load_api_key``) e nunca entra em
resposta, erro ou arquivo.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import threading
import uuid
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from . import __version__, config, image, usage

SAIDA_ENV = "OPENIA_MCP_SAIDA"
MAX_PROMPT_CHARS = 4_000
TIMEOUT_CONSULTA_S = 20.0
TIMEOUT_GERACAO_S = 180.0

# Falhas de antes da cobrança. As outras podem ter gerado (e cobrado) sem entregar.
_SEM_COBRANCA = (
    image.ImageAuthenticationError,
    image.ImageLimitError,
    image.ImageModelError,
    image.ImageValidationError,
)
_DEPOIS_DE_GERAR = {"output_too_large", "response_too_large"}

# Uma geração por vez: cada uma confere o que sobrou da anterior.
_gerando = threading.Lock()

_CONSULTA = ToolAnnotations(read_only_hint=True, open_world_hint=True)

servidor = MCPServer(
    "openia",
    version=__version__,
    instructions=(
        "Gera imagem pelo OpenRouter, pago com o crédito da pessoa. Antes de gerar, "
        "chame preco_do_modelo e diga o custo estimado; depois, diga o custo real. "
        "Uma imagem por vez."
    ),
    log_level="WARNING",
)


def _chave() -> str:
    try:
        chave = config.validate_api_key(config.load_api_key() or "")
    except ValueError:
        chave = ""
    # Fora do ASCII visível, o erro do cabeçalho HTTP repetiria a chave no log.
    if not re.fullmatch(r"[\x21-\x7e]+", chave):
        raise ToolError("nenhuma chave válida do OpenRouter está configurada.")
    return chave


def _limite(chave: str) -> usage.KeyLimit:
    """O teto da chave; chave sem teto não serve para agente."""
    try:
        limite = usage.fetch_key_limit(chave, timeout=TIMEOUT_CONSULTA_S)
    except usage.UsageError as exc:
        raise ToolError(f"não deu para conferir o limite da chave: {exc}") from None
    if limite.limit is None:
        raise ToolError(
            "esta chave do OpenRouter não tem limite de gasto, e sem ele um agente "
            "poderia gastar todo o saldo. Em openrouter.ai → Keys, crie uma chave só "
            "para os agentes, com limite de crédito, e troque aqui."
        )
    return limite


def _preco(modelo: str, chave: str, resolucao: str | None) -> image.ImagePrice:
    try:
        preco = image.estimate_image_price(
            modelo, chave, resolution=resolucao, timeout=TIMEOUT_CONSULTA_S
        )
    except image.ImageError as exc:
        raise ToolError(f"não deu para consultar o preço: {exc.message}") from None
    if preco is None:
        raise ToolError(
            "o OpenRouter não informa o preço deste modelo; escolha outro modelo."
        )
    return preco


def _pasta_de_saida() -> Path:
    pasta = Path(os.environ.get(SAIDA_ENV) or Path.home() / "openia-imagens")
    if not pasta.is_absolute():
        raise ToolError(f"{SAIDA_ENV} precisa ser um caminho absoluto.")
    try:
        pasta.mkdir(parents=True, exist_ok=True)
    except OSError:
        raise ToolError("não foi possível criar a pasta de saída.") from None
    return pasta


@servidor.tool(annotations=_CONSULTA)
def listar_modelos_de_imagem() -> list[str]:
    """Lista os modelos que geram imagem no OpenRouter. Não gasta crédito."""
    try:
        modelos = image.list_image_models(
            _chave(), timeout=TIMEOUT_CONSULTA_S, retries=1
        )
    except image.ImageError as exc:
        raise ToolError(exc.message) from None
    return [modelo.id for modelo in modelos if "image" in modelo.output_modalities]


@servidor.tool(annotations=_CONSULTA)
def preco_do_modelo(modelo: str, resolucao: str | None = None) -> dict[str, object]:
    """Estima o custo, em US$, de UMA imagem do modelo. Não gasta crédito.

    Chame antes de gerar_imagem, com a mesma resolução (512, 1K, 2K ou 4K), e diga
    a faixa à pessoa.
    """
    preco = _preco(modelo, _chave(), resolucao)
    return {
        "modelo": modelo,
        "custoMinimoUsd": preco.min_usd,
        "custoEstimadoUsd": preco.max_usd,
        "aproximado": preco.approximate,
    }


@servidor.tool(annotations=_CONSULTA)
def consultar_saldo() -> dict[str, object]:
    """Mostra o teto de gasto da chave, o que resta dele e o saldo da conta, em US$."""
    chave = _chave()
    limite = _limite(chave)
    saldo = None
    with contextlib.suppress(usage.UsageError):
        saldo = usage.fetch_usage(chave, timeout=TIMEOUT_CONSULTA_S).remaining
    return {
        "limiteDaChaveUsd": limite.limit,
        "restanteDaChaveUsd": limite.remaining,
        "renovacaoDoLimite": limite.reset,
        "gastoHojeUsd": limite.used_today,
        "saldoDaContaUsd": saldo,
    }


@servidor.tool(
    annotations=ToolAnnotations(
        read_only_hint=False,
        destructive_hint=False,
        idempotent_hint=False,
        open_world_hint=True,
    )
)
def gerar_imagem(
    prompt: str,
    modelo: str,
    custo_estimado_usd: float,
    proporcao: str | None = None,
    resolucao: str | None = None,
    qualidade: str | None = None,
) -> dict[str, object]:
    """Gera UMA imagem e GASTA crédito do OpenRouter.

    custo_estimado_usd é o custoEstimadoUsd de preco_do_modelo para o mesmo modelo
    e a mesma resolução: é o valor que a pessoa vê ao aprovar. Depois, diga a ela o
    custoUsd, que é o custo real. Se o erro disser "resultado desconhecido", não
    repita: a imagem pode já ter sido cobrada.

    proporcao: 1:1, 16:9, 9:16… resolucao: 512, 1K, 2K ou 4K. qualidade: low, medium
    ou high. Nem todo modelo aceita todas.
    """
    if len(prompt) > MAX_PROMPT_CHARS:
        raise ToolError(f"a descrição passa de {MAX_PROMPT_CHARS} caracteres.")
    chave = _chave()
    with _gerando:
        limite = _limite(chave)
        preco = _preco(modelo, chave, resolucao)
        # Escrito pelo avesso para um valor estranho (NaN) recusar, não passar.
        if not preco.max_usd <= custo_estimado_usd:
            raise ToolError(
                f"o custo estimado é de até US$ {preco.max_usd:.4f}, mais do que os "
                f"US$ {custo_estimado_usd:.4f} mostrados à pessoa. Nada foi gasto: "
                "diga o valor certo e peça de novo."
            )
        if limite.remaining <= 0:
            raise ToolError(
                f"o teto desta chave acabou (limite de US$ {limite.limit:.2f}). "
                "Nada foi gasto."
            )
        if preco.max_usd > limite.remaining:
            raise ToolError(
                f"restam US$ {limite.remaining:.4f} no teto desta chave, e a imagem "
                f"pode custar até US$ {preco.max_usd:.4f}. Nada foi gasto."
            )
        pedido = image.ImageRequest(
            model=modelo,
            prompt=prompt,
            output_dir=_pasta_de_saida(),
            resolution=resolucao,
            aspect_ratio=proporcao,
            quality=qualidade,
            timeout=TIMEOUT_GERACAO_S,
            # Repetir depois de um timeout pode cobrar duas vezes.
            retries=0,
            idempotency_key=uuid.uuid4().hex,
        )
        try:
            resultado = image.generate_image(pedido, chave)
        except image.ImageError as exc:
            if isinstance(exc, _SEM_COBRANCA) and exc.code not in _DEPOIS_DE_GERAR:
                raise ToolError(exc.message) from None
            raise ToolError(
                f"resultado desconhecido: {exc.message} A imagem pode ter sido gerada "
                "e cobrada. Não repita sozinho: confira com consultar_saldo e pergunte "
                "à pessoa."
            ) from None

    recibo = {
        **resultado.to_dict(),
        "prompt": prompt,
        "custoEstimadoUsd": preco.max_usd,
    }
    saida = resultado.outputs[0]
    # O recibo é gravado por último: quem vigia a pasta só o vê com a imagem pronta.
    # Sem ele a imagem continua valendo, e já foi paga.
    with contextlib.suppress(image.ImageStorageError):
        image._atomic_write(
            saida.path.with_name(f"openia-image-{resultado.request_id}.json"),
            json.dumps(recibo, ensure_ascii=False).encode("utf-8"),
        )
    return {
        "arquivo": str(saida.path),
        "mime": saida.mime,
        "bytes": saida.bytes,
        "modelo": resultado.model,
        "custoEstimadoUsd": preco.max_usd,
        "custoUsd": resultado.cost_usd,
    }
