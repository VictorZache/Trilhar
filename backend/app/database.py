import os
import sqlite3
import json
import httpx

from app.config import DB_PATH, DATA_DIR, TURSO_DATABASE_URL, TURSO_AUTH_TOKEN
from app.hq_piloto import MISSAO_PILOTO_GITHUB


class _TursoRow:
    """Imita sqlite3.Row suportando row[0], row['coluna'] e dict(row)."""
    def __init__(self, cols, values):
        self._cols = list(cols)
        self._values = list(values)
        self._map = dict(zip(self._cols, self._values))

    def keys(self):
        return self._cols

    def __getitem__(self, key):
        if isinstance(key, (int, slice)):
            return self._values[key]
        return self._map[key]

    def get(self, key, default=None):
        return self._map.get(key, default)

    def __iter__(self):
        return iter(self._values)

    def __len__(self):
        return len(self._values)


def _encode_arg(val):
    if val is None:
        return {"type": "null"}
    if isinstance(val, bool):
        return {"type": "integer", "value": "1" if val else "0"}
    if isinstance(val, int):
        return {"type": "integer", "value": str(val)}
    if isinstance(val, float):
        return {"type": "float", "value": val}
    return {"type": "text", "value": str(val)}


def _decode_cell(cell):
    ctype = cell.get("type")
    if ctype == "null":
        return None
    val = cell.get("value")
    if ctype == "integer":
        return int(val)
    if ctype == "float":
        return float(val)
    return val


class _TursoCursor:
    def __init__(self, conn):
        self._conn = conn
        self._rows = []
        self._idx = 0
        self.lastrowid = None

    def execute(self, sql, params=()):
        stmt = {"sql": sql}
        if params:
            stmt["args"] = [_encode_arg(p) for p in params]

        resp = self._conn._client.post(
            self._conn._endpoint,
            headers=self._conn._headers,
            json={"requests": [{"type": "execute", "stmt": stmt}, {"type": "close"}]},
        )
        resp.raise_for_status()
        data = resp.json()
        item = data["results"][0]
        if item.get("type") == "error":
            msg = item.get("error", {}).get("message", "Erro no Turso")
            if "UNIQUE constraint" in msg or "constraint" in msg.lower():
                raise sqlite3.IntegrityError(msg)
            raise sqlite3.OperationalError(msg)

        res = item["response"]["result"]
        cols = [c["name"] for c in res.get("cols", [])]
        self._rows = [
            _TursoRow(cols, [_decode_cell(cell) for cell in r])
            for r in res.get("rows", [])
        ]
        self._idx = 0
        rowid = res.get("last_insert_rowid")
        self.lastrowid = int(rowid) if rowid is not None else None
        return self

    def fetchone(self):
        if self._idx >= len(self._rows):
            return None
        row = self._rows[self._idx]
        self._idx += 1
        return row

    def fetchall(self):
        rest = self._rows[self._idx:]
        self._idx = len(self._rows)
        return rest


class _TursoConn:
    def __init__(self, url: str, token: str):
        base = url.replace("libsql://", "https://").rstrip("/")
        self._endpoint = f"{base}/v2/pipeline"
        self._headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        self._client = httpx.Client(timeout=15.0)

    def cursor(self):
        return _TursoCursor(self)

    def commit(self):
        pass

    def close(self):
        self._client.close()


def get_conn():
    if TURSO_DATABASE_URL and TURSO_AUTH_TOKEN:
        return _TursoConn(TURSO_DATABASE_URL, TURSO_AUTH_TOKEN)
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _garantir_trilha_piloto_hq(c):
    """Garante de forma idempotente que a Trilha Introdutória de GitHub exista mesmo em bancos já criados."""
    nome_trilha = "Introdução ao GitHub"
    c.execute("SELECT id FROM trilhas WHERE nome = ?", (nome_trilha,))
    row = c.fetchone()
    if not row:
        c.execute(
            "INSERT INTO trilhas (nome, descricao, icone, cor, ordem) VALUES (?, ?, ?, ?, ?)",
            (
                nome_trilha,
                "Aprenda na prática como se conectar ao repositório de um projeto real no GitHub.",
                "code",
                "#030213",
                0,
            ),
        )
        trilha_id = c.lastrowid
    else:
        trilha_id = row[0]

    c.execute(
        "SELECT id FROM missoes WHERE trilha_id = ? AND tipo_jogo = ?",
        (trilha_id, "hq_investigacao"),
    )
    missao_row = c.fetchone()
    dados_json = json.dumps(MISSAO_PILOTO_GITHUB, ensure_ascii=False)
    if not missao_row:
        c.execute(
            "INSERT INTO missoes (trilha_id, titulo, descricao, tipo_jogo, dados_jogo, ordem) VALUES (?, ?, ?, ?, ?, ?)",
            (
                trilha_id,
                MISSAO_PILOTO_GITHUB["meta"]["titulo"],
                MISSAO_PILOTO_GITHUB["meta"]["objetivo"],
                "hq_investigacao",
                dados_json,
                1,
            ),
        )
    else:
        c.execute(
            "UPDATE missoes SET dados_jogo = ? WHERE id = ?",
            (dados_json, missao_row[0]),
        )

    # Remove todas as outras trilhas e seus conteúdos, mantendo apenas Introdução ao GitHub
    c.execute(
        "DELETE FROM resposta_missao WHERE missao_id IN (SELECT id FROM missoes WHERE trilha_id != ?)",
        (trilha_id,),
    )
    c.execute("DELETE FROM progresso_trilha WHERE trilha_id != ?", (trilha_id,))
    c.execute("DELETE FROM missoes WHERE trilha_id != ?", (trilha_id,))
    c.execute("DELETE FROM trilhas WHERE id != ?", (trilha_id,))


def init_db():
    conn = get_conn()
    try:
        c = conn.cursor()
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                tipo TEXT DEFAULT 'aluno',
                quiz_feito INTEGER DEFAULT 0,
                carreira_recomendada TEXT
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT UNIQUE NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS alunos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL,
                quiz_feito INTEGER DEFAULT 0
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS resultados_quiz (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aluno_id INTEGER NOT NULL,
                carreira TEXT NOT NULL,
                pontuacao INTEGER NOT NULL,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (aluno_id) REFERENCES users(id)
            )
            """
        )
        c.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='resultados_quiz'"
        )
        rq_row = c.fetchone()
        if rq_row and "REFERENCES alunos(id)" in (rq_row[0] or ""):
            c.execute("DROP TABLE resultados_quiz")
            c.execute(
                """
                CREATE TABLE resultados_quiz (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    aluno_id INTEGER NOT NULL,
                    carreira TEXT NOT NULL,
                    pontuacao INTEGER NOT NULL,
                    criado_em TEXT NOT NULL,
                    FOREIGN KEY (aluno_id) REFERENCES users(id)
                )
                """
            )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS trilhas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                descricao TEXT,
                icone TEXT DEFAULT 'code',
                cor TEXT DEFAULT '#0052ff',
                ordem INTEGER DEFAULT 0
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS missoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trilha_id INTEGER NOT NULL,
                titulo TEXT NOT NULL,
                descricao TEXT,
                tipo_jogo TEXT DEFAULT 'ordem',
                dados_jogo TEXT,
                ordem INTEGER DEFAULT 0,
                FOREIGN KEY (trilha_id) REFERENCES trilhas(id)
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS progresso_trilha (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aluno_id INTEGER NOT NULL,
                trilha_id INTEGER NOT NULL,
                missao_atual INTEGER DEFAULT 1,
                concluida INTEGER DEFAULT 0,
                FOREIGN KEY (aluno_id) REFERENCES users(id),
                FOREIGN KEY (trilha_id) REFERENCES trilhas(id),
                UNIQUE(aluno_id, trilha_id)
            )
            """
        )
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS resposta_missao (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                aluno_id INTEGER NOT NULL,
                missao_id INTEGER NOT NULL,
                correto INTEGER DEFAULT 0,
                criado_em TEXT NOT NULL,
                FOREIGN KEY (aluno_id) REFERENCES users(id),
                FOREIGN KEY (missao_id) REFERENCES missoes(id)
            )
            """
        )
        _garantir_trilha_piloto_hq(c)
        conn.commit()
    finally:
        conn.close()

    # Garante colunas tipo, quiz_feito e carreira_recomendada em bancos existentes
    conn = get_conn()
    try:
        c = conn.cursor()
        try:
            c.execute("ALTER TABLE users ADD COLUMN tipo TEXT DEFAULT 'aluno'")
        except sqlite3.OperationalError:
            pass
        try:
            c.execute("ALTER TABLE users ADD COLUMN quiz_feito INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass
        try:
            c.execute("ALTER TABLE users ADD COLUMN carreira_recomendada TEXT")
        except sqlite3.OperationalError:
            pass
        try:
            c.execute("ALTER TABLE users ADD COLUMN bio TEXT DEFAULT ''")
        except sqlite3.OperationalError:
            pass
        try:
            c.execute("ALTER TABLE users ADD COLUMN escola TEXT DEFAULT ''")
        except sqlite3.OperationalError:
            pass
        conn.commit()
    finally:
        conn.close()
