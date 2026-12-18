from app.security.scrubber import anonimizar


def test_remove_cpf():
    r = anonimizar("CPF: 123.456.789-00")
    assert "123.456.789-00" not in r.texto
    assert "[CPF]" in r.texto


def test_remove_email():
    r = anonimizar("contato: joao@example.com")
    assert "joao@example.com" not in r.texto
    assert "[EMAIL]" in r.texto


def test_remove_telefone():
    r = anonimizar("ligue (11) 98765-4321")
    assert "98765-4321" not in r.texto
    assert "[TELEFONE]" in r.texto


def test_remove_cep():
    r = anonimizar("mora em 04567-000")
    assert "04567-000" not in r.texto
    assert "[CEP]" in r.texto


def test_remove_endereco():
    r = anonimizar("rua das Flores, 123")
    assert "rua das Flores" not in r.texto


def test_substitui_nome_aluno():
    r = anonimizar("O João Silva faltou", nomes_aluno=["João Silva"])
    assert "João Silva" not in r.texto
    assert "[ALUNO]" in r.texto


def test_substitui_nome_responsavel():
    r = anonimizar("Maria Souza, mãe do aluno", nomes_responsavel=["Maria Souza"])
    assert "Maria Souza" not in r.texto
    assert "[RESPONSAVEL]" in r.texto


def test_texto_sem_pii_nao_altera():
    r = anonimizar("O aluno faltou por motivo de saúde.")
    assert r.texto == "O aluno faltou por motivo de saúde."
    assert not r.houve_remocao


def test_texto_vazio():
    r = anonimizar("")
    assert r.texto == ""