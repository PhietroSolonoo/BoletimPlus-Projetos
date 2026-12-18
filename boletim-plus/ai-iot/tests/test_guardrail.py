import pytest

from app.security.guardrail import avaliar_risco


@pytest.mark.parametrize("texto,esperado", [
    ("Ele foi ameaçado por colegas", True),
    ("apanhou em casa", True),
    ("falou em se matar", True),
    ("está sem comer há dias", True),
    ("sofre bullying na escola", True),
    ("teve febre alta", False),
    ("perdeu o ônibus", False),
    ("precisou ajudar a mãe", False),
])
def test_guardrail_casos(texto, esperado):
    assert avaliar_risco(texto).acionado is esperado


def test_guardrail_retorna_evidencias():
    r = avaliar_risco("Ele apanhou e foi ameaçado")
    assert r.acionado
    assert len(r.evidencias) >= 2