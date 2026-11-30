from datetime import datetime, timezone
from app.models.quiz import ResultadoQuizRepository


resultado_repo = ResultadoQuizRepository()

TRILHA_GITHUB = {
    "id": "github",
    "nome": "Introdução ao GitHub",
    "descricao": "Aprenda na prática como se conectar ao repositório de um projeto real no GitHub.",
    "icone": "code",
    "cor": "#5c65c0",
}


def calcular_resultado(respostas: dict) -> dict:
    """
    respostas: dict {questao_id: carreira_id_escolhida}
    Mantém o quiz ativo e direciona o resultado final exclusivamente para a trilha Introdução ao GitHub.
    """
    total = max(len(respostas), 1)
    pontos = len(respostas)

    return {
        "carreira": TRILHA_GITHUB,
        "pontos": pontos,
        "total": total,
        "ranking": [("github", pontos)],
        "todas_carreiras": [TRILHA_GITHUB],
    }