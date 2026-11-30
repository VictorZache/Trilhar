from fastapi import APIRouter, HTTPException, status, Depends
from typing import List

from app.schemas import (
    UserCreate, UserUpdate, UserResponse,
    TrilhaCreate, TrilhaUpdate, TrilhaResponse, MissaoResponse,
)
from app.models.user import UserRepository
from app.models.trilha import TrilhaRepository, MissaoRepository
from app.database import get_conn
from app.controllers.auth import hash_senha, verificar_senha
import sqlite3

router = APIRouter(prefix="/api", tags=["api"])

user_repo = UserRepository()
trilha_repo = TrilhaRepository()
missao_repo = MissaoRepository()


def _user_to_dict(user) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "tipo": user.tipo,
        "quiz_feito": user.quiz_feito,
        "carreira_recomendada": getattr(user, "carreira_recomendada", None),
        "bio": getattr(user, "bio", ""),
        "escola": getattr(user, "escola", ""),
    }


def _trilha_to_dict(trilha) -> dict:
    return {
        "id": trilha.id,
        "nome": trilha.nome,
        "descricao": trilha.descricao,
        "icone": trilha.icone,
        "cor": trilha.cor,
        "ordem": trilha.ordem,
    }


# ==================== USERS CRUD ====================

@router.get("/users", response_model=List[UserResponse], status_code=status.HTTP_200_OK)
def listar_users():
    """Lista todos os usuários."""
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute(
            "SELECT id, username, email, password_hash, created_at, tipo, quiz_feito, carreira_recomendada, bio, escola FROM users ORDER BY id"
        )
        rows = c.fetchall()
        return [UserResponse(**dict(row)) for row in rows]
    finally:
        conn.close()


@router.get("/users/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
def obter_user(user_id: int):
    """Obtém um usuário pelo ID."""
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute(
            "SELECT id, username, email, password_hash, created_at, tipo, quiz_feito, carreira_recomendada, bio, escola FROM users WHERE id = ?",
            (user_id,),
        )
        row = c.fetchone()
        if not row:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")
        return UserResponse(**dict(row))
    finally:
        conn.close()


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def criar_user(user_data: UserCreate):
    """Cria um novo usuário."""
    if user_repo.exists(user_data.username, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Usuário ou email já cadastrado",
        )

    from datetime import datetime, timezone
    criado_em = datetime.now(timezone.utc).isoformat()
    senha_hash = hash_senha(user_data.password)
    user_repo.create(
        username=user_data.username,
        email=user_data.email,
        password_hash=senha_hash,
        created_at=criado_em,
        tipo=user_data.tipo,
    )
    usuario = user_repo.get_by_username(user_data.username)
    return UserResponse(**_user_to_dict(usuario))


@router.put("/users/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
def atualizar_user(user_id: int, user_data: UserUpdate):
    """Atualiza um usuário existente."""
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE id = ?", (user_id,))
        if not c.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")

        updates = []
        valores = []
        if user_data.email is not None:
            updates.append("email = ?")
            valores.append(user_data.email)
        if user_data.password is not None:
            updates.append("password_hash = ?")
            valores.append(hash_senha(user_data.password))
        if user_data.tipo is not None:
            updates.append("tipo = ?")
            valores.append(user_data.tipo)
        if user_data.bio is not None:
            updates.append("bio = ?")
            valores.append(user_data.bio)
        if user_data.escola is not None:
            updates.append("escola = ?")
            valores.append(user_data.escola)

        if not updates:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nenhum campo para atualizar")

        valores.append(user_id)
        c.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", tuple(valores))
        conn.commit()

        c.execute(
            "SELECT id, username, email, password_hash, created_at, tipo, quiz_feito, carreira_recomendada, bio, escola FROM users WHERE id = ?",
            (user_id,),
        )
        row = c.fetchone()
        return UserResponse(**dict(row))
    finally:
        conn.close()


@router.delete("/users/{user_id}", status_code=status.HTTP_200_OK)
def deletar_user(user_id: int):
    """Deleta um usuário pelo ID."""
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("SELECT id FROM users WHERE id = ?", (user_id,))
        if not c.fetchone():
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")
        c.execute("DELETE FROM users WHERE id = ?", (user_id,))
        conn.commit()
        return {"detail": "Usuário deletado com sucesso"}
    finally:
        conn.close()


# ==================== TRILHAS CRUD ====================

@router.get("/trilhas", response_model=List[TrilhaResponse], status_code=status.HTTP_200_OK)
def listar_trilhas():
    """Lista todas as trilhas."""
    trilhas = trilha_repo.listar_todas()
    return [TrilhaResponse(**_trilha_to_dict(t)) for t in trilhas]


@router.get("/trilhas/{trilha_id}", response_model=TrilhaResponse, status_code=status.HTTP_200_OK)
def obter_trilha_api(trilha_id: int):
    """Obtém uma trilha pelo ID."""
    trilha = trilha_repo.get_por_id(trilha_id)
    if not trilha:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trilha não encontrada")
    return TrilhaResponse(**_trilha_to_dict(trilha))


@router.post("/trilhas", response_model=TrilhaResponse, status_code=status.HTTP_201_CREATED)
def criar_trilha(trilha_data: TrilhaCreate):
    """Cria uma nova trilha."""
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute(
            "INSERT INTO trilhas (nome, descricao, icone, cor, ordem) VALUES (?, ?, ?, ?, ?)",
            (
                trilha_data.nome,
                trilha_data.descricao,
                trilha_data.icone,
                trilha_data.cor,
                trilha_data.ordem,
            ),
        )
        conn.commit()
        trilha_id = c.lastrowid
        c.execute(
            "SELECT id, nome, descricao, icone, cor, ordem FROM trilhas WHERE id = ?",
            (trilha_id,),
        )
        row = c.fetchone()
        return TrilhaResponse(**dict(row))
    finally:
        conn.close()


@router.put("/trilhas/{trilha_id}", response_model=TrilhaResponse, status_code=status.HTTP_200_OK)
def atualizar_trilha(trilha_id: int, trilha_data: TrilhaUpdate):
    """Atualiza uma trilha existente."""
    trilha = trilha_repo.get_por_id(trilha_id)
    if not trilha:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trilha não encontrada")

    conn = get_conn()
    try:
        c = conn.cursor()
        updates = []
        valores = []
        if trilha_data.nome is not None:
            updates.append("nome = ?")
            valores.append(trilha_data.nome)
        if trilha_data.descricao is not None:
            updates.append("descricao = ?")
            valores.append(trilha_data.descricao)
        if trilha_data.icone is not None:
            updates.append("icone = ?")
            valores.append(trilha_data.icone)
        if trilha_data.cor is not None:
            updates.append("cor = ?")
            valores.append(trilha_data.cor)
        if trilha_data.ordem is not None:
            updates.append("ordem = ?")
            valores.append(trilha_data.ordem)

        if not updates:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Nenhum campo para atualizar")

        valores.append(trilha_id)
        c.execute(f"UPDATE trilhas SET {', '.join(updates)} WHERE id = ?", tuple(valores))
        conn.commit()

        c.execute(
            "SELECT id, nome, descricao, icone, cor, ordem FROM trilhas WHERE id = ?",
            (trilha_id,),
        )
        row = c.fetchone()
        return TrilhaResponse(**dict(row))
    finally:
        conn.close()


@router.delete("/trilhas/{trilha_id}", status_code=status.HTTP_200_OK)
def deletar_trilha(trilha_id: int):
    """Deleta uma trilha pelo ID."""
    trilha = trilha_repo.get_por_id(trilha_id)
    if not trilha:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trilha não encontrada")

    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute("DELETE FROM trilhas WHERE id = ?", (trilha_id,))
        conn.commit()
        return {"detail": "Trilha deletada com sucesso"}
    finally:
        conn.close()


# ==================== MISSOES (leitura) ====================

@router.get("/trilhas/{trilha_id}/missoes", response_model=List[MissaoResponse], status_code=status.HTTP_200_OK)
def listar_missoes_da_trilha(trilha_id: int):
    """Lista todas as missões de uma trilha."""
    trilha = trilha_repo.get_por_id(trilha_id)
    if not trilha:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trilha não encontrada")
    missoes = missao_repo.listar_por_trilha(trilha_id)
    return [
        MissaoResponse(
            id=m.id,
            trilha_id=m.trilha_id,
            titulo=m.titulo,
            descricao=m.descricao,
            tipo_jogo=m.tipo_jogo,
            ordem=m.ordem,
        )
        for m in missoes
    ]


@router.get("/missoes/{missao_id}", response_model=MissaoResponse, status_code=status.HTTP_200_OK)
def obter_missao_api(missao_id: int):
    """Obtém uma missão pelo ID."""
    missao = missao_repo.get_por_id(missao_id)
    if not missao:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Missão não encontrada")
    return MissaoResponse(
        id=missao.id,
        trilha_id=missao.trilha_id,
        titulo=missao.titulo,
        descricao=missao.descricao,
        tipo_jogo=missao.tipo_jogo,
        ordem=missao.ordem,
    )
