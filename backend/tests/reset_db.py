import argparse
import os
import sqlite3
import sys

# Garante que os imports de "app.*" funcionem tanto da raiz do projeto quanto de dentro de backend/
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.config import DB_PATH  # noqa: E402
from app.database import init_db  # noqa: E402


def resetar_banco(forcar: bool = False) -> None:
    if not forcar:
        print(f"Banco alvo: {DB_PATH}")
        resposta = input(
            "Isso apagará TODOS os usuários, sessões, quizzes e progressos. Continuar? [s/N]: "
        ).strip().lower()
        if resposta not in {"s", "sim", "y", "yes"}:
            print("Operação cancelada.")
            return

    arquivos_sqlite = [
        DB_PATH,
        f"{DB_PATH}-wal",
        f"{DB_PATH}-shm",
        f"{DB_PATH}-journal",
    ]

    for caminho in arquivos_sqlite:
        if os.path.exists(caminho):
            try:
                os.remove(caminho)
            except PermissionError:
                print(
                    "\nErro: o arquivo do banco está em uso.\n"
                    "Pare o servidor uvicorn (Ctrl + C) no terminal e tente novamente."
                )
                sys.exit(1)

    init_db()

    conn = sqlite3.connect(DB_PATH)
    try:
        c = conn.cursor()
        usuarios = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        sessoes = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        trilhas = c.execute("SELECT COUNT(*) FROM trilhas").fetchone()[0]
        missoes = c.execute("SELECT COUNT(*) FROM missoes").fetchone()[0]
    finally:
        conn.close()

    print("\nPlataforma resetada com sucesso!")
    print(f"- Banco: {DB_PATH}")
    print(f"- Usuários: {usuarios} | Sessões: {sessoes}")
    print(f"- Trilhas: {trilhas} | Missões: {missoes}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reseta todos os dados da plataforma Trilhar.")
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Executa o reset sem pedir confirmação.",
    )
    args = parser.parse_args()
    resetar_banco(forcar=args.force)