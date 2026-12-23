"""Testes do servidor MCP contra um OpenRouter de mentira (HTTP local, sem crédito)."""

from __future__ import annotations

import base64
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import anyio
import pytest
from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

from openia import image, mcp_server, usage

CHAVE = "sk-or-v1-chave-de-mentira-0123456789"
MODELO = "acme/pincel"
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk"
    "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def _catalogo():
    return {
        "data": [
            {
                "id": MODELO,
                "architecture": {
                    "input_modalities": ["text"],
                    "output_modalities": ["image"],
                },
                "supported_parameters": {"resolution": {}, "aspect_ratio": {}},
            }
        ]
    }


class OpenRouterFalso:
    """Responde às rotas usadas e anota o que recebeu; ``geracao`` troca o POST."""

    def __init__(self):
        self.recebidos: list[tuple[str, str]] = []
        self.autorizacoes: set[str | None] = set()
        self.chave = {
            "limit": 2,
            "limit_remaining": 1.5,
            "limit_reset": "daily",
            "usage_daily": 0.5,
        }
        self.precos = [{"billable": "output_image", "unit": "image", "cost_usd": 0.04}]
        self.uso: dict | None = {"cost": 0.0385}
        self.geracao = None
        falso = self

        class Rota(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _responder(self, status, corpo):
                dados = json.dumps(corpo).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(dados)))
                self.end_headers()
                self.wfile.write(dados)

            def _anotar(self):
                falso.recebidos.append((self.command, self.path))
                falso.autorizacoes.add(self.headers.get("Authorization"))

            def do_GET(self):
                self._anotar()
                if self.path == "/key":
                    return self._responder(200, {"data": falso.chave})
                if self.path == "/credits":
                    return self._responder(
                        200, {"data": {"total_credits": 10, "total_usage": 4}}
                    )
                if self.path == "/images/models":
                    return self._responder(200, _catalogo())
                if self.path == f"/images/models/{MODELO}/endpoints":
                    return self._responder(
                        200, {"endpoints": [{"pricing": falso.precos}]}
                    )
                return self._responder(404, {"error": {"message": "nope"}})

            def do_POST(self):
                self._anotar()
                self.rfile.read(int(self.headers["Content-Length"]))
                if falso.geracao:
                    return falso.geracao(self)
                corpo = {
                    "data": [
                        {
                            "b64_json": base64.b64encode(PNG).decode(),
                            "media_type": "image/png",
                        }
                    ]
                }
                if falso.uso is not None:
                    corpo["usage"] = falso.uso
                return self._responder(200, corpo)

        self.servidor = ThreadingHTTPServer(("127.0.0.1", 0), Rota)
        self.servidor.daemon_threads = True
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.servidor.server_port}"

    @property
    def posts(self):
        return [caminho for metodo, caminho in self.recebidos if metodo == "POST"]


@pytest.fixture
def openrouter(monkeypatch, tmp_path):
    falso = OpenRouterFalso()
    monkeypatch.setattr(image, "IMAGE_API_URL", f"{falso.url}/images")
    monkeypatch.setattr(image, "IMAGE_MODELS_URL", f"{falso.url}/images/models")
    monkeypatch.setattr(usage, "KEY_URL", f"{falso.url}/key")
    monkeypatch.setattr(usage, "CREDITS_URL", f"{falso.url}/credits")
    monkeypatch.setenv("OPENROUTER_API_KEY", CHAVE)
    monkeypatch.setenv(mcp_server.SAIDA_ENV, str(tmp_path / "saida"))
    yield falso
    falso.servidor.shutdown()
    falso.servidor.server_close()


def _chamar(ferramenta, **argumentos):
    """Chama pelo protocolo; devolve ``(erro, dados ou texto)`` sem deixar a chave passar."""

    async def _executar():
        async with Client(mcp_server.servidor) as cliente:
            return await cliente.call_tool(ferramenta, argumentos)

    resposta = anyio.run(_executar)
    assert CHAVE not in resposta.model_dump_json()
    texto = resposta.content[0].text if resposta.content else ""
    return resposta.is_error, texto if resposta.is_error else json.loads(texto)


def _gerar(**mudancas):
    pedido = {
        "prompt": "um gato astronauta",
        "modelo": MODELO,
        "custo_estimado_usd": 0.04,
    }
    return _chamar("gerar_imagem", **{**pedido, **mudancas})


def test_oferece_quatro_ferramentas_e_so_uma_gasta():
    async def _listar():
        async with Client(mcp_server.servidor) as cliente:
            return (await cliente.list_tools()).tools

    ferramentas = {t.name: t.annotations.read_only_hint for t in anyio.run(_listar)}
    assert ferramentas == {
        "listar_modelos_de_imagem": True,
        "preco_do_modelo": True,
        "consultar_saldo": True,
        "gerar_imagem": False,
    }


def test_gera_e_devolve_o_custo_real_ao_lado_do_estimado(openrouter, tmp_path):
    erro, dados = _gerar(resolucao="1K", proporcao="16:9")

    assert not erro
    assert dados["custoEstimadoUsd"] == 0.04
    assert dados["custoUsd"] == 0.0385
    arquivo = Path(dados["arquivo"])
    assert arquivo.read_bytes() == PNG
    assert arquivo.parent == (tmp_path / "saida").resolve()
    assert openrouter.posts == ["/images"]
    assert openrouter.autorizacoes == {f"Bearer {CHAVE}"}

    recibo = json.loads(next(arquivo.parent.glob("*.json")).read_text("utf-8"))
    assert recibo["outputs"][0]["path"] == dados["arquivo"]
    assert (recibo["version"], recibo["ok"]) == (1, True)
    assert recibo["custoUsd"] == 0.0385
    assert recibo["prompt"] == "um gato astronauta"
    assert CHAVE not in json.dumps(recibo)


def test_custo_real_ausente_nao_vira_zero(openrouter):
    openrouter.uso = None
    erro, dados = _gerar()
    assert not erro
    assert dados["custoUsd"] is None


@pytest.mark.parametrize(
    ("chave", "trecho"),
    [
        ({"limit": None, "limit_remaining": None}, "não tem limite de gasto"),
        ({"limit": 2, "limit_remaining": 0}, "o teto desta chave acabou"),
        ({"limit": 2, "limit_remaining": 0.03}, "restam US$ 0.0300"),
        ({"limit": 2}, "não deu para conferir o limite"),
        ({}, "não deu para conferir o limite"),
    ],
)
def test_sem_teto_que_cubra_a_imagem_nada_e_gerado(openrouter, chave, trecho):
    openrouter.chave = chave
    erro, texto = _gerar()
    assert erro
    assert trecho in texto
    assert openrouter.posts == []


def test_custo_maior_do_que_o_mostrado_a_pessoa_nao_gera(openrouter):
    erro, texto = _gerar(custo_estimado_usd=0.001)
    assert erro
    assert "até US$ 0.0400" in texto
    assert openrouter.posts == []


def test_modelo_sem_preco_nao_gera(openrouter):
    openrouter.precos = [
        {"billable": "output_image", "unit": "image", "cost_usd": None}
    ]
    erro, texto = _gerar(custo_estimado_usd=99)
    assert erro
    assert "não informa o preço" in texto
    assert openrouter.posts == []


def test_timeout_faz_um_pedido_so_e_diz_que_o_resultado_e_desconhecido(
    openrouter, monkeypatch
):
    monkeypatch.setattr(mcp_server, "TIMEOUT_GERACAO_S", 0.5)
    openrouter.geracao = lambda rota: time.sleep(1.5)
    erro, texto = _gerar()
    assert erro
    assert "resultado desconhecido" in texto
    assert openrouter.posts == ["/images"]


def test_limite_esgotado_no_meio_diz_que_e_o_limite(openrouter):
    openrouter.geracao = lambda rota: rota._responder(
        403, {"error": {"message": f"Key limit exceeded (total limit) {CHAVE}"}}
    )
    erro, texto = _gerar()
    assert erro
    assert "limite de gasto desta chave" in texto
    assert "resultado desconhecido" not in texto


@pytest.mark.parametrize("corpo", [{"data": []}, {"data": ["x" * 5_000]}])
def test_resposta_estragada_depois_de_pagar_avisa_que_pode_ter_cobrado(
    openrouter, monkeypatch, corpo
):
    monkeypatch.setattr(image, "MAX_RESPONSE_BYTES", 4_000)
    openrouter.geracao = lambda rota: rota._responder(200, corpo)
    erro, texto = _gerar()
    assert erro
    assert "pode ter sido gerada e cobrada" in texto


def test_geracoes_simultaneas_conferem_o_teto_uma_de_cada_vez(openrouter):
    """Duas chamadas juntas, teto para uma: a segunda precisa ver o gasto da primeira."""
    openrouter.chave = {"limit": 2, "limit_remaining": 0.05}

    def _gastar(rota):
        time.sleep(0.3)
        openrouter.chave = {"limit": 2, "limit_remaining": 0.01}
        rota._responder(200, {"data": [{"b64_json": base64.b64encode(PNG).decode()}]})

    openrouter.geracao = _gastar
    resultados = []

    async def _duas():
        async with Client(mcp_server.servidor) as cliente:

            async def _uma():
                pedido = {"prompt": "x", "modelo": MODELO, "custo_estimado_usd": 0.04}
                resposta = await cliente.call_tool("gerar_imagem", pedido)
                resultados.append(resposta.is_error)

            async with anyio.create_task_group() as grupo:
                grupo.start_soon(_uma)
                grupo.start_soon(_uma)

    anyio.run(_duas)
    assert sorted(resultados) == [False, True]
    assert openrouter.posts == ["/images"]


def test_preco_e_saldo(openrouter):
    openrouter.precos = [
        {
            "billable": "output_image",
            "unit": "image",
            "cost_usd": 0.05,
            "variant": "1k",
        },
        {"billable": "output_image", "unit": "image", "cost_usd": 0.6, "variant": "4k"},
        {"billable": "input_image", "unit": "image", "cost_usd": 9},
    ]
    _, todas = _chamar("preco_do_modelo", modelo=MODELO)
    assert (todas["custoMinimoUsd"], todas["custoEstimadoUsd"]) == (0.05, 0.6)
    _, em_1k = _chamar("preco_do_modelo", modelo=MODELO, resolucao="1K")
    assert (em_1k["custoEstimadoUsd"], em_1k["aproximado"]) == (0.05, False)

    openrouter.precos = [
        {"billable": "output_image", "unit": "token", "cost_usd": 3e-5}
    ]
    _, por_token = _chamar("preco_do_modelo", modelo=MODELO)
    assert por_token["aproximado"] is True
    assert por_token["custoEstimadoUsd"] == pytest.approx(0.24)

    _, saldo = _chamar("consultar_saldo")
    assert saldo == {
        "limiteDaChaveUsd": 2.0,
        "restanteDaChaveUsd": 1.5,
        "renovacaoDoLimite": "daily",
        "gastoHojeUsd": 0.5,
        "saldoDaContaUsd": 6.0,
    }
    openrouter.chave = {"limit": None, "limit_remaining": None}
    erro, texto = _chamar("consultar_saldo")
    assert erro
    assert "não tem limite de gasto" in texto


@pytest.mark.parametrize(
    "chave", ["", "outra-coisa", "sk-or-v1-com\nquebra-0123456789"]
)
def test_chave_que_nao_serve_e_recusada_sem_aparecer(
    openrouter, monkeypatch, capfd, chave
):
    monkeypatch.setenv("OPENROUTER_API_KEY", chave)
    monkeypatch.setattr(mcp_server.config, "_read_store", lambda: {"keys": {}})
    erro, texto = _gerar()
    assert erro
    assert "nenhuma chave válida" in texto
    assert "quebra" not in texto + capfd.readouterr().err
    assert openrouter.recebidos == []


def test_openia_mcp_por_stdio_nao_mostra_a_chave(openrouter, tmp_path):
    """O comando de verdade, em outro processo: a chave só existe no ambiente dele."""
    comando = (
        "import sys; from openia import image, usage, cli\n"
        f"image.IMAGE_API_URL = '{openrouter.url}/images'\n"
        f"image.IMAGE_MODELS_URL = '{openrouter.url}/images/models'\n"
        f"usage.KEY_URL = '{openrouter.url}/key'\n"
        "sys.argv = ['openia', 'mcp']; cli.entrypoint()"
    )
    parametros = StdioServerParameters(
        command=sys.executable,
        args=["-c", comando],
        env={
            "OPENROUTER_API_KEY": CHAVE,
            mcp_server.SAIDA_ENV: str(tmp_path / "stdio"),
        },
    )
    log = tmp_path / "stderr.txt"

    async def _executar(errlog):
        async with Client(stdio_client(parametros, errlog=errlog)) as cliente:
            pedido = {"prompt": "x", "modelo": MODELO, "custo_estimado_usd": 0.04}
            return await cliente.call_tool("gerar_imagem", pedido)

    with log.open("w", encoding="utf-8") as errlog:
        resposta = anyio.run(_executar, errlog)

    assert not resposta.is_error, resposta.content
    assert CHAVE not in resposta.model_dump_json() + log.read_text("utf-8")
    assert json.loads(resposta.content[0].text)["custoUsd"] == 0.0385
