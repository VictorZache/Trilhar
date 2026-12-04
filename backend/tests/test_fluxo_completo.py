import json
import re
import sqlite3
import time
import os
import sys

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import config, database
from app.main import app


@pytest.fixture
def client_isolado(tmp_path, monkeypatch) -> TestClient:
    """Cria um banco SQLite temporário e isolado para não afetar o data/app.db real."""
    db_temporario = tmp_path / "test_trilhar.db"
    monkeypatch.setattr(config, "DB_PATH", str(db_temporario))
    monkeypatch.setattr(database, "DB_PATH", str(db_temporario))
    database.init_db()
    return TestClient(app)


def _extrair_id(padrao: str, html: str, contexto: str) -> int:
    match = re.search(padrao, html)
    assert match is not None, f"Não foi possível encontrar {contexto} no HTML retornado."
    return int(match.group(1))


def test_fluxo_completo_aluno(client_isolado: TestClient) -> None:
    client = client_isolado
    sufixo = int(time.time())
    usuario = f"estudante_{sufixo}"
    email = f"{usuario}@teste.com"
    senha_teste = "123456"

    # 1. Landing Page pública
    r_home = client.get("/")
    assert r_home.status_code == 200, f"Landing page retornou {r_home.status_code}."
    assert "Trilhar" in r_home.text, "Nome da plataforma não apareceu na landing page."

    # 2. Tela de Cadastro e criação de conta
    r_cadastro_get = client.get("/cadastro")
    assert r_cadastro_get.status_code == 200, "Falha ao abrir a página /cadastro."
    assert "Tipo de conta" in r_cadastro_get.text, "Campo 'Tipo de conta' ausente em /cadastro."

    r_cadastro_post = client.post(
        "/cadastro",
        data={
            "username": usuario,
            "email": email,
            "senha": senha_teste,
            "confirmar_senha": senha_teste,
            "tipo": "aluno",
        },
        follow_redirects=False,
    )
    assert r_cadastro_post.status_code in (302, 303), (
        f"Cadastro deveria redirecionar, mas retornou {r_cadastro_post.status_code}."
    )
    assert "/aluno/quiz" in r_cadastro_post.headers.get("location", ""), (
        f"Destino inesperado após cadastro: {r_cadastro_post.headers.get('location')}"
    )
    assert "session_token" in client.cookies, "Cookie 'session_token' não foi definido após cadastro."

    # 3. Quiz Vocacional (25 perguntas -> resultado exclusivo Introdução ao GitHub)
    r_quiz_get = client.get("/aluno/quiz")
    assert r_quiz_get.status_code == 200, "Falha ao carregar o quiz em /aluno/quiz."

    questoes_ids = re.findall(r'name="questoes_ids"\s+value="(\d+)"', r_quiz_get.text)
    assert len(questoes_ids) == 25, f"Esperava 25 questões no quiz, mas encontrei {len(questoes_ids)}."

    payload_quiz: list[tuple[str, str]] = [("questoes_ids", qid) for qid in questoes_ids]
    for qid in questoes_ids:
        payload_quiz.append((f"q{qid}", "desenvolvimento"))

    r_quiz_post = client.post("/aluno/quiz", data=payload_quiz)
    assert r_quiz_post.status_code == 200, "Falha ao enviar respostas do quiz."
    assert "Introdução ao GitHub" in r_quiz_post.text, (
        "O resultado do quiz deveria recomendar exclusivamente 'Introdução ao GitHub'."
    )

    # 4. Dashboard após concluir o quiz
    r_dash = client.get("/dashboard")
    assert r_dash.status_code == 200, "Falha ao acessar /dashboard autenticado."
    assert usuario in r_dash.text, "Nome do usuário logado não apareceu no dashboard."
    assert "Já concluído" in r_dash.text, "Dashboard não marcou o quiz como concluído."

    # 5. Listagem de trilhas (apenas Introdução ao GitHub) e abertura da trilha
    conn = sqlite3.connect(config.DB_PATH)
    try:
        total_trilhas = conn.execute("SELECT COUNT(*) FROM trilhas").fetchone()[0]
    finally:
        conn.close()
    assert total_trilhas == 1, f"Banco deveria ter apenas 1 trilha ativa, mas possui {total_trilhas}."

    r_trilhas = client.get("/estudante/trilhas")
    assert r_trilhas.status_code == 200, "Falha ao abrir /estudante/trilhas."
    assert "Introdução ao GitHub" in r_trilhas.text, "Trilha 'Introdução ao GitHub' não listada."

    trilha_id = _extrair_id(r"/estudante/trilha/(\d+)", r_trilhas.text, "o ID da trilha")
    r_trilha = client.get(f"/estudante/trilha/{trilha_id}")
    assert r_trilha.status_code == 200, f"Falha ao abrir a trilha {trilha_id}."
    assert "Primeiro Dia: Conectando ao Repositório" in r_trilha.text, (
        "Missão piloto de GitHub não encontrada na trilha."
    )

    # 6. Execução e conclusão da missão HQ Investigativa
    missao_id = _extrair_id(
        rf"/estudante/trilha/{trilha_id}/missao/(\d+)",
        r_trilha.text,
        "o ID da missão",
    )
    r_missao_get = client.get(f"/estudante/trilha/{trilha_id}/missao/{missao_id}")
    assert r_missao_get.status_code == 200, f"Falha ao abrir a missão {missao_id}."

    resposta_hq = {
        "cenas_concluidas": ["cena_1_chegada", "cena_2_computador", "cena_3_alivio"],
        "respostas_quiz": {"q1": 0, "q2": 1, "q3": 1},
    }
    r_missao_post = client.post(
        f"/estudante/trilha/{trilha_id}/missao/{missao_id}",
        data={
            "tipo_jogo": "hq_investigacao",
            "resposta": json.dumps(resposta_hq),
        },
    )
    assert r_missao_post.status_code == 200, "Falha ao enviar a resposta da missão HQ."
    assert "Missão concluída!" in r_missao_post.text, (
        f"Esperava aprovação na missão HQ, mas obteve outro retorno."
    )

    # 7. Perfil estilo GitHub (visualização e atualização de bio/escola)
    r_perfil_get = client.get("/perfil")
    assert r_perfil_get.status_code == 200, "Falha ao acessar /perfil."
    assert usuario in r_perfil_get.text, "Nome do usuário não apareceu na página de perfil."

    r_perfil_post = client.post(
        "/perfil",
        data={
            "bio": "Estudante de TI aprendendo Git e GitHub.",
            "escola": "ETE Porto Digital",
        },
        follow_redirects=True,
    )
    assert r_perfil_post.status_code == 200, "Falha ao atualizar dados em /perfil."
    assert "ETE Porto Digital" in r_perfil_post.text, "Escola atualizada não apareceu no perfil."

    # 8. Logout, bloqueio de rota protegida e novo login
    r_logout = client.post("/logout", follow_redirects=False)
    assert r_logout.status_code in (302, 303), "Logout deveria redirecionar."

    r_dash_bloqueado = client.get("/dashboard", follow_redirects=False) 
    assert r_dash_bloqueado.status_code in (302, 303, 307), (
        f"Dashboard deveria bloquear acesso após logout, mas retornou {r_dash_bloqueado.status_code}."
    )
    assert "/login" in r_dash_bloqueado.headers.get("location", ""), (
        "Usuário deslogado deveria ser redirecionado para /login."
    )

    r_login = client.post(
        "/login",
        data={"username": usuario, "senha": senha_teste},
        follow_redirects=False,
    )
    assert r_login.status_code in (302, 303), "Login com credenciais válidas deveria redirecionar."
    assert "/dashboard" in r_login.headers.get("location", ""), (
        f"Login deveria levar ao /dashboard, mas levou para {r_login.headers.get('location')}."
    )