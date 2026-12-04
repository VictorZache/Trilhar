from fastapi import Request, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime, timedelta, timezone
import secrets

from app.controllers.auth import cadastrar_usuario, autenticar_usuario
from app.controllers.auth import obter_usuario_logado
from app.config import SESSION_DURATION_DAYS, TEMPLATES_DIR
from app.models.session import SessionRepository
from app.database import get_conn
from app.controllers.trilha import listar_trilhas

session_repo = SessionRepository()
templates = Jinja2Templates(directory=TEMPLATES_DIR)

def landing_page(request: Request):
    token = request.cookies.get("session_token")
    usuario = obter_usuario_logado(token)
    return templates.TemplateResponse(
        "landing.html", {"request": request, "user": usuario}
    )


def cadastro_page(request: Request):
    return templates.TemplateResponse(
        "cadastro.html", {"request": request, "erro": None, "sucesso": None}
    )


def cadastro_post(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    senha: str = Form(...),
    confirmar_senha: str = Form(...),
    tipo: str = Form("aluno"),
):
    sucesso, mensagem, usuario = cadastrar_usuario(
        username, email, senha, confirmar_senha, tipo
    )
    if not sucesso:
        return templates.TemplateResponse(
            "cadastro.html",
            {"request": request, "erro": mensagem, "sucesso": None},
            status_code=400,
        )

    # Se cadastrou como aluno, fazer login automático e ir para o quiz
    if tipo == "aluno":
        expira = datetime.now(timezone.utc) + timedelta(days=SESSION_DURATION_DAYS)
        token = secrets.token_urlsafe(32)
        session_repo.create(usuario.id, token, expira)
        resp = RedirectResponse("/aluno/quiz", status_code=status.HTTP_302_FOUND)
        resp.set_cookie(
            "session_token",
            token,
            httponly=True,
            secure=False,
            samesite="lax",
            expires=expira,
        )
        return resp

    return templates.TemplateResponse(
        "cadastro.html",
        {"request": request, "erro": None, "sucesso": mensagem},
    )


def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "erro": None})


def login_post(
    request: Request,
    username: str = Form(...),
    senha: str = Form(...),
):
    sucesso, mensagem, usuario, token = autenticar_usuario(username, senha)
    if not sucesso:
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "erro": mensagem},
            status_code=401,
        )

    expira = None
    from datetime import datetime, timedelta, timezone
    from app.config import SESSION_DURATION_DAYS

    expira = datetime.now(timezone.utc) + timedelta(days=SESSION_DURATION_DAYS)

    # Se for aluno e nao fez o quiz, redireciona para o quiz de carreira
    destino = "/aluno/quiz" if (
        usuario.get("tipo") == "aluno" and not usuario.get("quiz_feito")
    ) else "/dashboard"
    resp = RedirectResponse(destino, status_code=status.HTTP_302_FOUND)

    resp.set_cookie(
        "session_token",
        token,
        httponly=True,
        secure=False,
        samesite="lax",
        expires=expira,
    )
    return resp


def dashboard_get(request: Request):
    token = request.cookies.get("session_token")
    usuario = obter_usuario_logado(token)
    if not usuario:
        return RedirectResponse("/login")
    return templates.TemplateResponse(
        "dashboard.html", {"request": request, "user": usuario}
    )


# ✅ DEPOIS (apaga o cookie E remove a sessão do banco)
def logout(request: Request):
    token = request.cookies.get("session_token")
    if token:
        session_repo.delete(token)
    resp = RedirectResponse("/login", status_code=status.HTTP_302_FOUND)
    resp.delete_cookie("session_token")
    return resp

def perfil_get(request: Request):
    token = request.cookies.get("session_token")
    usuario = obter_usuario_logado(token)
    if not usuario:
        return RedirectResponse("/login")

    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("SELECT bio, escola, created_at FROM users WHERE id = ?", (usuario["id"],))
        row = c.fetchone()
        bio = (row["bio"] if row and row["bio"] else "") or ""
        escola = (row["escola"] if row and row["escola"] else "") or ""
        created_at = row["created_at"][:10] if row and row["created_at"] else ""

        c.execute(
            """
            SELECT m.titulo, r.correto, r.criado_em, t.nome AS trilha_nome
            FROM resposta_missao r
            JOIN missoes m ON m.id = r.missao_id
            JOIN trilhas t ON t.id = m.trilha_id
            WHERE r.aluno_id = ?
            ORDER BY r.id DESC
            """,
            (usuario["id"],),
        )
        respostas = [dict(r) for r in c.fetchall()]
    finally:
        conn.close()

    trilhas = listar_trilhas(usuario["id"], usuario.get("carreira_recomendada"))

    # Contagem por dia nos últimos 84 dias (12 semanas) para o gráfico estilo GitHub
    por_dia = {}
    total_acertos = 0
    for r in respostas:
        dia = (r["criado_em"] or "")[:10]
        if dia:
            por_dia[dia] = por_dia.get(dia, 0) + 1
        if r["correto"]:
            total_acertos += 1

    hoje = datetime.now(timezone.utc).date()
    grade_dias = []
    for offset in range(83, -1, -1):
        d = (hoje - timedelta(days=offset)).isoformat()
        qtd = por_dia.get(d, 0)
        nivel = 0 if qtd == 0 else (1 if qtd == 1 else (2 if qtd <= 3 else 3))
        grade_dias.append({"data": d, "qtd": qtd, "nivel": nivel})

    perfil = {
        "bio": bio,
        "escola": escola,
        "membro_desde": created_at,
        "trilhas": trilhas,
        "grade_dias": grade_dias,
        "total_atividades": len(respostas),
        "total_acertos": total_acertos,
        "atividades_recentes": respostas[:6],
        "trilhas_concluidas": sum(1 for t in trilhas if t.get("concluida")),
    }

    return templates.TemplateResponse(
        "perfil.html",
        {"request": request, "user": usuario, "perfil": perfil},
    )


def perfil_post(request: Request, bio: str = "", escola: str = ""):
    token = request.cookies.get("session_token")
    usuario = obter_usuario_logado(token)
    if not usuario:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute(
            "UPDATE users SET bio = ?, escola = ? WHERE id = ?",
            (bio.strip()[:220], escola.strip()[:100], usuario["id"]),
        )
        conn.commit()
    finally:
        conn.close()

    return RedirectResponse("/perfil", status_code=status.HTTP_303_SEE_OTHER)
