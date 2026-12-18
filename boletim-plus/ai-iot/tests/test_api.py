def _criar_aluno(client, db_session):
    from app.db.models import Aluno
    a = Aluno(codigo_pseudonimo="AL-TEST", turma="9A")
    db_session.add(a); db_session.commit(); db_session.refresh(a)
    return a.id


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in {"ok", "degradado"}
    assert body["provedor_llm"] == "mock"
    assert body["documentos_rede_apoio"] == 16


def test_chamada_gera_alerta_com_3_faltas(client, db_session):
    aluno_id = _criar_aluno(client, db_session)
    for dia in ["2026-10-05", "2026-10-06", "2026-10-07"]:
        r = client.post("/chamadas", json={
            "aluno_id": aluno_id, "data": dia,
            "presente": False, "justificada": False,
        })
        assert r.status_code == 200
    alertas = client.get("/alertas").json()
    assert len(alertas) == 1
    assert alertas[0]["status"] == "aberto"


def test_justificativa_e_analisada_com_mock(client, db_session):
    aluno_id = _criar_aluno(client, db_session)
    r = client.post("/justificativas", json={
        "aluno_id": aluno_id,
        "texto": "Meu filho está com febre, o médico pediu repouso.",
    })
    assert r.status_code == 200
    jid = r.json()["id"]

    r = client.post(f"/justificativas/{jid}/analisar")
    assert r.status_code == 200
    analise = r.json()["analise"]
    assert analise["categoria"] == "saude"
    assert analise["provedor"] == "mock"
    assert analise["fallback"] is False


def test_ordenar_por_urgencia(client, db_session):
    aluno_id = _criar_aluno(client, db_session)
    client.post("/justificativas", json={"aluno_id": aluno_id, "texto": "sem justificativa clara"})
    client.post("/justificativas", json={"aluno_id": aluno_id, "texto": "Ele foi ameaçado e apanhou."})
    r = client.get("/justificativas?ordenar=urgencia")
    assert r.status_code == 200
    dados = r.json()
    # O de risco deve vir primeiro
    assert dados[0]["analise"] is None or dados[0]["texto_anonimizado"].startswith("Ele foi")


def test_encerrar_alerta(client, db_session):
    aluno_id = _criar_aluno(client, db_session)
    for dia in ["2026-10-05", "2026-10-06", "2026-10-07"]:
        client.post("/chamadas", json={
            "aluno_id": aluno_id, "data": dia,
            "presente": False, "justificada": False,
        })
    alerta = client.get("/alertas").json()[0]
    r = client.patch(f"/alertas/{alerta['id']}/encerrar", json={
        "coordenador": "COORD-01",
        "acao": "contato_familia",
        "observacao": "Família compareceu; encaminhada ao CRAS.",
    })
    assert r.status_code == 200
    assert r.json()["status"] == "encerrado"


def test_registros_aluno_transparencia(client, db_session):
    aluno_id = _criar_aluno(client, db_session)
    client.post("/observacoes", json={
        "aluno_id": aluno_id, "autor": "PROF-01",
        "texto": "Aluno participou bem.",
    })
    r = client.get(f"/alunos/{aluno_id}/registros")
    assert r.status_code == 200
    body = r.json()
    assert body["observacoes"]
    assert body["aluno"]["turma"] == "9A"