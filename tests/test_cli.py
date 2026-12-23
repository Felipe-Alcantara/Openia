"""Testes da lógica de navegação do menu (sem terminal interativo real)."""

from __future__ import annotations

import io
import json
import urllib.error

import pytest
from typer.testing import CliRunner

from openia import cli
from openia import config, image as image_service, models
from openia.interfaces import registry

VALID_KEY = "sk-or-v1-" + "a" * 40


def test_version_is_available_for_external_launcher_detection():
    result = CliRunner().invoke(cli.app, ["--version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == "0.2.1"


def test_list_json_expoe_contrato_sanitizado_de_interfaces():
    result = CliRunner().invoke(cli.app, ["list", "--json"])

    assert result.exit_code == 0, result.stdout
    payload = json.loads(result.stdout)
    assert [item["key"] for item in payload["interfaces"]] == [
        iface.key for iface in registry.all_interfaces()
    ]
    assert all(
        "env_keys" not in item and "api_key" not in item
        for item in payload["interfaces"]
    )
    openclaw = next(item for item in payload["interfaces"] if item["key"] == "openclaw")
    assert openclaw["supportsModelSelection"] is True


def test_models_json_expoe_apenas_campos_publicos(monkeypatch):
    monkeypatch.setattr(
        cli.models,
        "load_models",
        lambda force_refresh=False: [
            models.Model(
                id="anthropic/claude-sonnet-4",
                vendor="anthropic",
                name="Claude Sonnet 4",
                completion_price=0.000015,
            ),
            models.Model(
                id="openai/gpt-5",
                vendor="openai",
                name="GPT-5",
                completion_price=0.00001,
                created=1754587413,
                expiration_date="2027-02-09",
            ),
        ],
    )

    result = CliRunner().invoke(cli.app, ["models", "--json"])

    assert result.exit_code == 0, result.stdout
    assert json.loads(result.stdout) == {
        "models": [
            {
                "id": "anthropic/claude-sonnet-4",
                "vendor": "anthropic",
                "name": "Claude Sonnet 4",
                "completionPrice": 0.000015,
            },
            {
                "id": "openai/gpt-5",
                "vendor": "openai",
                "name": "GPT-5",
                "completionPrice": 0.00001,
                "created": 1754587413,
                "expiration_date": "2027-02-09",
            },
        ]
    }


def test_key_status_json_nao_revela_a_chave(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "_KEYS_PATH", tmp_path / "keys.json")
    monkeypatch.setattr(config, "_LEGACY_ENV_PATH", tmp_path / ".env")
    monkeypatch.delenv(config.ENV_VAR, raising=False)
    config.add_key("felixo", VALID_KEY)

    result = CliRunner().invoke(cli.app, ["key", "status", "--json"])

    assert result.exit_code == 0, result.stdout
    assert json.loads(result.stdout) == {
        "configured": True,
        "active": "felixo",
        "storedKeys": 1,
    }
    assert VALID_KEY not in result.stdout


def test_key_set_stdin_grava_sem_colocar_segredo_no_argumento_ou_saida(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(config, "_KEYS_PATH", tmp_path / "keys.json")
    monkeypatch.setattr(config, "_LEGACY_ENV_PATH", tmp_path / ".env")
    monkeypatch.delenv(config.ENV_VAR, raising=False)

    result = CliRunner().invoke(
        cli.app,
        ["key", "set-stdin", "felixo", "--json"],
        input=f"{VALID_KEY}\n",
    )

    assert result.exit_code == 0, result.stdout
    assert json.loads(result.stdout) == {"ok": True, "configured": True}
    assert config.load_api_key() == VALID_KEY
    assert VALID_KEY not in result.stdout


def test_image_cli_emite_json_versionado_sem_interacao(tmp_path, monkeypatch):
    capturado = {}
    output = tmp_path / "openia-image-pedido-1-1.png"

    def fake_generate(request, api_key, **kwargs):
        capturado["request"] = request
        capturado["api_key"] = api_key
        return image_service.ImageResult(
            request_id="pedido-1",
            model=request.model,
            outputs=(image_service.ImageOutput(output, "image/png", 10),),
            created_at="2026-09-14T01:00:00.000Z",
            completed_at="2026-09-14T01:00:01.000Z",
        )

    monkeypatch.setattr(cli.config, "load_api_key", lambda: VALID_KEY)
    monkeypatch.setattr(cli.image_service, "generate_image", fake_generate)

    result = CliRunner().invoke(
        cli.app,
        [
            "image",
            "uma casa na floresta",
            "--model",
            "openai/gpt-image-1",
            "--output-dir",
            str(tmp_path),
            "--count",
            "2",
            "--reference",
            "https://example.com/ref.png",
            "--idempotency-key",
            "pedido-1",
            "--json",
        ],
    )

    assert result.exit_code == 0, result.stdout
    assert json.loads(result.stdout)["version"] == 1
    assert json.loads(result.stdout)["outputs"][0]["path"] == str(output)
    assert capturado["api_key"] == VALID_KEY
    assert capturado["request"].count == 2
    assert capturado["request"].references == ("https://example.com/ref.png",)
    assert VALID_KEY not in result.stdout


def test_image_cli_erro_de_chave_e_json_seguro(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.config, "load_api_key", lambda: None)

    result = CliRunner().invoke(
        cli.app,
        [
            "image",
            "um desenho",
            "--model",
            "openai/gpt-image-1",
            "--output-dir",
            str(tmp_path),
            "--json",
        ],
    )

    assert result.exit_code == 3
    payload = json.loads(result.stdout)
    assert payload == {
        "version": 1,
        "ok": False,
        "error": {
            "code": "missing_key",
            "message": "nenhuma chave do OpenRouter foi configurada.",
        },
    }


def test_image_cli_limite_da_chave_sai_com_codigo_5_e_json_seguro(tmp_path, monkeypatch):
    # O Felixo lê este envelope e a saída 5 para dizer "aumente o limite da
    # chave" em vez de "chave rejeitada" (saída 3). O 403 vale em qualquer fase:
    # o double responde igual ao catálogo e ao POST.
    monkeypatch.setattr(cli.config, "load_api_key", lambda: VALID_KEY)
    corpo = json.dumps(
        {"error": {"code": 403, "message": "Key limit exceeded (total limit)"}}
    ).encode()

    def fake_urlopen(req, timeout=None):
        raise urllib.error.HTTPError(
            req.full_url, 403, "Forbidden", {}, io.BytesIO(corpo)
        )

    monkeypatch.setattr(image_service.urllib.request, "urlopen", fake_urlopen)

    result = CliRunner().invoke(
        cli.app,
        [
            "image",
            "um desenho",
            "--model",
            "openai/gpt-image-1",
            "--output-dir",
            str(tmp_path),
            "--retries",
            "0",
            "--json",
        ],
    )

    assert result.exit_code == 5, result.stdout
    payload = json.loads(result.stdout)
    assert payload["ok"] is False
    assert payload["error"] == {
        "code": "key_limit",
        "message": "o limite de gasto desta chave do OpenRouter acabou; aumente o "
        "limite da chave ou use outra.",
    }
    assert "total limit" not in result.stdout
    assert VALID_KEY not in result.stdout


def test_image_cli_validacao_de_opcao_nao_vaza_traceback(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.config, "load_api_key", lambda: VALID_KEY)

    result = CliRunner().invoke(
        cli.app,
        [
            "image",
            "um desenho",
            "--model",
            "openai/gpt-image-1",
            "--output-dir",
            str(tmp_path),
            "--count",
            "muitos",
            "--json",
        ],
    )

    assert result.exit_code == 2
    payload = json.loads(result.stdout)
    assert payload["error"]["code"] == "invalid_request"
    assert "Traceback" not in result.stdout


def test_decide_mode_voltar_cancela(monkeypatch):
    """Escolher voltar (0) em 'como autenticar' deve cancelar, não avançar."""
    # _pick_from devolve None quando o usuário escolhe voltar.
    monkeypatch.setattr(cli, "_pick_from", lambda *a, **k: None)
    iface = registry.get("claudecode")  # suporta assinatura → faz a pergunta
    with pytest.raises(cli._Cancelado):
        cli._decide_mode(iface, subscription=False, provider=False)


def test_decide_mode_openrouter_e_assinatura(monkeypatch):
    iface = registry.get("claudecode")
    # idx 0 = OpenRouter (provider=True)
    monkeypatch.setattr(cli, "_pick_from", lambda *a, **k: 0)
    assert cli._decide_mode(iface, False, False) is True
    # idx 1 = assinatura (provider=False)
    monkeypatch.setattr(cli, "_pick_from", lambda *a, **k: 1)
    assert cli._decide_mode(iface, False, False) is False


def test_decide_mode_sem_assinatura_sempre_provider():
    """Interface que não suporta assinatura nunca pergunta: é sempre provider."""
    iface = registry.get("opencode")
    assert cli._decide_mode(iface, False, False) is True


def test_pick_from_zero_devolve_none(monkeypatch):
    """Escolher 0 (voltar) devolve None, nunca um índice."""
    monkeypatch.setattr(cli.ui, "ask_number", lambda *a, **k: 0)
    assert cli._pick_from("t", ["a", "b"]) is None


def test_pick_from_repete_ate_opcao_valida(monkeypatch):
    """Opção fora do intervalo repete o menu (em loop) até uma escolha válida."""
    respostas = iter([99, -1, 2])
    monkeypatch.setattr(cli.ui, "ask_number", lambda *a, **k: next(respostas))
    assert cli._pick_from("t", ["a", "b"]) == 1


def test_choose_workdir_zero_cancela(monkeypatch):
    """Digitar 0 no passo da pasta cancela e volta ao menu (bug: antes virava
    'a pasta não existe: 0' num loop sem saída)."""
    import typer

    monkeypatch.setattr(typer, "prompt", lambda *a, **k: "0")
    iface = registry.get("claudecode")
    with pytest.raises(cli._Cancelado):
        cli._choose_workdir(iface)


def test_relaunch_cmd_provider_com_modelo():
    """Relançamento no terminal novo vira `openia run` com flags explícitas —
    sem prompt repetido e sem segredo no comando."""
    iface = registry.get("claudecode")
    cmd = cli._relaunch_cmd(
        iface, use_provider=True, model_id="anthropic/x", cwd="/tmp/proj"
    )
    assert cmd[1:] == [
        "-m",
        "openia",
        "run",
        "claudecode",
        "--provider",
        "-m",
        "anthropic/x",
        "-C",
        "/tmp/proj",
    ]
    assert not any("sk-" in parte for parte in cmd)  # nenhuma chave viaja por argumento


def test_relaunch_cmd_assinatura_sem_modelo():
    """Modo assinatura não passa modelo (não há provider); pasta ainda vai por -C."""
    iface = registry.get("claudecode")
    cmd = cli._relaunch_cmd(iface, use_provider=False, model_id=None, cwd="/tmp/proj")
    assert cmd[1:] == [
        "-m",
        "openia",
        "run",
        "claudecode",
        "--subscription",
        "-C",
        "/tmp/proj",
    ]


# --------------------------------------------------------------------------
# `run` testa a chave antes de lançar (Claude Code em -p ficava calado com 401)
# --------------------------------------------------------------------------
def _preparar_run(monkeypatch, check, instalada=True):
    chamadas = {"run": 0, "install": 0, "check": 0}

    def fake_check(chave, timeout=None):  # noqa: ARG001
        chamadas["check"] += 1
        return check

    def fake_install(iface):  # noqa: ARG001
        chamadas["install"] += 1

    def fake_run(iface, api_key, **kwargs):  # noqa: ARG001
        chamadas["run"] += 1
        return 0

    monkeypatch.setattr(cli.config, "load_api_key", lambda: VALID_KEY)
    monkeypatch.setattr(cli.usage, "check_api_key", fake_check)
    monkeypatch.setattr(cli.runner, "is_installed", lambda iface: instalada)
    monkeypatch.setattr(cli, "_install_with_consent", fake_install)
    monkeypatch.setattr(cli, "_show_setup_hint", lambda iface: None)
    monkeypatch.setattr(cli.runner, "run", fake_run)
    return chamadas


def _invocar_run(pasta, *flags):
    return CliRunner().invoke(
        cli.app, ["run", "claudecode", *flags, "--no-model", "--dir", str(pasta)]
    )


RECUSA = (
    "a chave foi rejeitada pelo OpenRouter (inválida, revogada ou sem "
    "permissão). Resposta do OpenRouter: User not found."
)


def test_run_chave_recusada_sai_com_codigo_3_sem_lancar(tmp_path, monkeypatch):
    chamadas = _preparar_run(
        monkeypatch, cli.usage.KeyCheck(cli.usage.CHAVE_RECUSADA, RECUSA)
    )

    result = _invocar_run(tmp_path, "--provider")

    assert result.exit_code == cli.CODIGO_CHAVE_RECUSADA == 3
    assert chamadas["run"] == 0
    assert "rejeitada pelo OpenRouter" in result.output
    assert "User not found" in result.output
    assert "openia key add" in result.output
    # Nenhum trecho da chave sai, nem o começo que o _mask mostraria.
    assert VALID_KEY[:12] not in result.output
    assert VALID_KEY[-8:] not in result.output


def test_run_chave_recusada_nao_instala_antes(tmp_path, monkeypatch):
    chamadas = _preparar_run(
        monkeypatch,
        cli.usage.KeyCheck(cli.usage.CHAVE_RECUSADA, "recusada"),
        instalada=False,
    )

    result = _invocar_run(tmp_path, "--provider")

    assert result.exit_code == 3
    assert chamadas["install"] == 0


def test_run_openrouter_fora_do_ar_avisa_e_lanca(tmp_path, monkeypatch):
    chamadas = _preparar_run(
        monkeypatch,
        cli.usage.KeyCheck(cli.usage.OPENROUTER_INDISPONIVEL, "sem rede"),
    )

    result = _invocar_run(tmp_path, "--provider")

    assert result.exit_code == 0, result.output
    assert chamadas["run"] == 1
    assert "a chave não pôde ser testada agora" in result.output
    assert "recusada" not in result.output


def test_run_saldo_zerado_avisa_e_lanca(tmp_path, monkeypatch):
    chamadas = _preparar_run(
        monkeypatch,
        cli.usage.KeyCheck(cli.usage.CHAVE_VALIDA, "ok", saldo_zerado=True),
    )

    result = _invocar_run(tmp_path, "--provider")

    assert result.exit_code == 0, result.output
    assert chamadas["run"] == 1
    assert "saldo" in result.output


def test_run_chave_valida_lanca_sem_aviso(tmp_path, monkeypatch):
    chamadas = _preparar_run(
        monkeypatch, cli.usage.KeyCheck(cli.usage.CHAVE_VALIDA, "ok")
    )

    result = _invocar_run(tmp_path, "--provider")

    assert result.exit_code == 0, result.output
    assert chamadas == {"run": 1, "install": 0, "check": 1}
    assert "saldo" not in result.output


def test_run_assinatura_nao_testa_chave(tmp_path, monkeypatch):
    chamadas = _preparar_run(
        monkeypatch, cli.usage.KeyCheck(cli.usage.CHAVE_RECUSADA, "recusada")
    )

    result = _invocar_run(tmp_path, "--subscription")

    assert result.exit_code == 0, result.output
    assert chamadas["check"] == 0
    assert chamadas["run"] == 1


def test_menu_chave_recusada_volta_ao_menu_sem_lancar(monkeypatch):
    chamadas = _preparar_run(
        monkeypatch, cli.usage.KeyCheck(cli.usage.CHAVE_RECUSADA, "recusada")
    )
    monkeypatch.setattr(cli, "_decide_mode", lambda *a, **k: True)
    # Sem pergunta "tentar mesmo assim?": 401/403 é definitivo.
    monkeypatch.setattr(
        cli.typer, "confirm", lambda *a, **k: pytest.fail("não deveria perguntar")
    )

    with pytest.raises(cli._Cancelado):
        cli._run_interface_flow_inner(registry.get("claudecode"))

    assert chamadas["run"] == 0
