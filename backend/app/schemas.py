from pydantic import BaseModel, Field
from typing import Optional, List


# ==================== USERS ====================

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=3, max_length=100)
    password: str = Field(..., min_length=6)
    tipo: Optional[str] = "aluno"


class UserUpdate(BaseModel):
    email: Optional[str] = Field(None, min_length=3, max_length=100)
    password: Optional[str] = Field(None, min_length=6)
    tipo: Optional[str] = None
    bio: Optional[str] = None
    escola: Optional[str] = None


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    tipo: str
    quiz_feito: int
    carreira_recomendada: Optional[str] = None
    bio: Optional[str] = ""
    escola: Optional[str] = ""

    class Config:
        from_attributes = True


# ==================== TRILHAS ====================

class TrilhaCreate(BaseModel):
    nome: str = Field(..., min_length=3, max_length=100)
    descricao: Optional[str] = ""
    icone: Optional[str] = "code"
    cor: Optional[str] = "#0052ff"
    ordem: Optional[int] = 99


class TrilhaUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=3, max_length=100)
    descricao: Optional[str] = None
    icone: Optional[str] = None
    cor: Optional[str] = None
    ordem: Optional[int] = None


class TrilhaResponse(BaseModel):
    id: int
    nome: str
    descricao: str
    icone: str
    cor: str
    ordem: int

    class Config:
        from_attributes = True


# ==================== MISSOES ====================

class MissaoResponse(BaseModel):
    id: int
    trilha_id: int
    titulo: str
    descricao: str
    tipo_jogo: str
    ordem: int

    class Config:
        from_attributes = True
