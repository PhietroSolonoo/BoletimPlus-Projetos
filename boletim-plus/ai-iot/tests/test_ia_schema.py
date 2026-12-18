import pytest
from pydantic import ValidationError

from app.ia.schema import AnaliseIAOut
from app.security.prompt import extrair_json


def test_schema_aceita_valido():
    a = AnaliseIAOut(
        categoria="saude", resumo="ok", urgencia="baixa",
        requer_atencao_humana=False, apoios_sugeridos=[],
        justificativa_da_urgencia="nada",
    )
    assert a.categoria == "saude"


def test_schema_forca_atencao_em_risco():
    a = AnaliseIAOut(
        categoria="risco_seguranca", resumo="ok", urgencia="baixa",
        requer_atencao_humana=False, apoios_sugeridos=[],
        justificativa_da_urgencia="nada",
    )
    assert a.requer_atencao_humana is True


def test_schema_forca_atencao_em_urgencia_alta():
    a = AnaliseIAOut(
        categoria="saude", resumo="ok", urgencia="alta",
        requer_atencao_humana=False, apoios_sugeridos=[],
        justificativa_da_urgencia="nada",
    )
    assert a.requer_atencao_humana is True


def test_schema_rejeita_categoria_invalida():
    with pytest.raises(ValidationError):
        AnaliseIAOut(
            categoria="banana", resumo="x", urgencia="baixa",
            requer_atencao_humana=False, apoios_sugeridos=[],
            justificativa_da_urgencia="x",
        )


def test_extrair_json_com_markdown():
    assert extrair_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_extrair_json_com_texto_ao_redor():
    assert extrair_json('Aqui: {"a": 1} fim') == {"a": 1}


def test_extrair_json_invalido():
    with pytest.raises(ValueError):
        extrair_json("nada de json")