from app.rag.retriever import get_index


def test_index_carrega_16_documentos():
    assert get_index().total_documentos == 16


def test_recupera_saude_para_febre():
    itens = get_index().recuperar("meu filho está com febre e o médico pediu repouso", min_score=0.1)
    assert itens
    assert any(i.categoria == "saude" or "saude" in i.fonte_id for i in itens)


def test_recupera_transporte_para_onibus():
    itens = get_index().recuperar("a linha de ônibus foi cortada", min_score=0.1)
    assert itens
    assert any("transporte" in i.fonte_id or "passe" in i.fonte_id for i in itens)


def test_recupera_vazio_para_consulta_sem_sentido():
    itens = get_index().recuperar("xkcd qwerty zzzz", min_score=0.9)
    assert itens == []


def test_trecho_pertence_verdadeiro():
    idx = get_index()
    itens = idx.recuperar("CAPS infantojuvenil saúde mental")
    assert itens
    item = itens[0]
    assert idx.trecho_pertence(item.fonte_id, item.trecho[:100])


def test_trecho_pertence_falso_para_texto_inventado():
    idx = get_index()
    assert not idx.trecho_pertence("caps-01", "texto que não existe na fonte")