from datetime import date

import pytest

from app.services.faltas import (
    RegistroPresenca,
    deve_gerar_alerta,
    faltas_consecutivas,
)


def _r(dia: int, presente: bool = False, justificada: bool = False, mes: int = 10):
    return RegistroPresenca(data=date(2026, mes, dia), presente=presente, justificada=justificada)


def test_sem_faltas_retorna_zero():
    assert faltas_consecutivas([_r(5, presente=True), _r(6, presente=True)]) == 0


def test_tres_faltas_seguidas():
    assert faltas_consecutivas([_r(5), _r(6), _r(7)]) == 3


def test_presenca_quebra_sequencia():
    assert faltas_consecutivas([_r(5), _r(6, presente=True), _r(7)]) == 1


def test_falta_justificada_quebra_sequencia():
    assert faltas_consecutivas([_r(5), _r(6, justificada=True), _r(7), _r(8)]) == 2


def test_fim_de_semana_nao_conta():
    # 2026-10-05 é segunda; 10 e 11 são sábado/domingo.
    # O aluno faltou dias 5, 6, 7, pulou o fds e faltou dia 12.
    # Logo, são 4 faltas na sequência letiva.
    registros = [_r(5), _r(6), _r(7), _r(12)]
    assert faltas_consecutivas(registros) == 4


def test_deve_gerar_alerta_limite_3():
    assert not deve_gerar_alerta([_r(5), _r(6)], 3)
    assert deve_gerar_alerta([_r(5), _r(6), _r(7)], 3)


def test_deve_gerar_alerta_limite_2():
    assert deve_gerar_alerta([_r(5), _r(6)], 2)


def test_limite_invalido():
    with pytest.raises(ValueError):
        deve_gerar_alerta([], 0)