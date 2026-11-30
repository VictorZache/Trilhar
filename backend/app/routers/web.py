from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse

from app.controllers.web import (
    landing_page,
    cadastro_page,
    cadastro_post,
    login_page,
    login_post,
    dashboard_get,
    logout,
    perfil_get,
    perfil_post,
)

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
async def root(request: Request):
    return landing_page(request)


@router.get("/login", response_class=HTMLResponse)
async def get_login(request: Request):
    return login_page(request)


@router.post("/login", response_class=HTMLResponse)
async def post_login(
    request: Request,
    username: str = Form(...),
    senha: str = Form(...),
):
    return login_post(request, username, senha)


@router.get("/cadastro", response_class=HTMLResponse)
async def get_cadastro(request: Request):
    return cadastro_page(request)


@router.post("/cadastro", response_class=HTMLResponse)
async def post_cadastro(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    senha: str = Form(...),
    confirmar_senha: str = Form(...),
    tipo: str = Form("aluno"),
):
    return cadastro_post(request, username, email, senha, confirmar_senha, tipo)


@router.get("/dashboard", response_class=HTMLResponse)
async def get_dashboard(request: Request):
    return dashboard_get(request)


@router.post("/logout")
async def post_logout(request: Request):
    return logout(request)

@router.get("/perfil", response_class=HTMLResponse)
async def get_perfil(request: Request):
    return perfil_get(request)


@router.post("/perfil", response_class=HTMLResponse)
async def post_perfil(
    request: Request,
    bio: str = Form(""),
    escola: str = Form(""),
):
    return perfil_post(request, bio, escola)
