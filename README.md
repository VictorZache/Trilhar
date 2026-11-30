# Trilhar - MVP

Plataforma educacional gamificada para orientação vocacional em TI. O aluno faz um quiz de carreira, recebe uma trilha recomendada e aprende por meio de missões interativas com minigames.

---

## O que o projeto tem

- Cadastro e login com senha criptografada (bcrypt)
- Dashboard protegido (só entra quem está logado)
- Quiz de carreira: 25 perguntas sorteadas de 75, com 10 carreiras de TI
- Trilhas de aprendizagem: 10 carreiras × 10 missões = 100 missões
- Minigames por missão (sequência, categoria, SQL, criptografia, etc.)
- Acompanhamento de progresso (missão atual, trilha concluída)
- Banco SQLite criado automaticamente
- Endpoints REST em JSON (/api/users, /api/trilhas, etc.)
- Documentação automática (Swagger) em /docs

---

## Stack

- Python 3.14 + FastAPI
- SQLite
- HTML/CSS (templates Jinja2)
- Uvicorn

---

## Como rodar

```powershell
cd "C:\Users\ZachW\Downloads\trilhar"
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:PYTHONPATH="backend"
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Acesse:
- http://127.0.0.1:8002 — login ou dashboard
- http://127.0.0.1:8002/docs — Swagger (documentação da API REST)

> Se a porta 8001 estiver ocupada, use a 8002 (como acima). Se quiser usar a 8001, mude --port 8002 para --port 8001.

---

## Endpoints principais

### Web (HTML)

| Método | Rota | O que faz |
|--------|------|-----------|
| GET | / | Redireciona para login ou dashboard |
| GET | /login | Página de login |
| POST | /login | Autentica |
| GET | /cadastro | Página de cadastro |
| POST | /cadastro | Cria usuário |
| GET | /dashboard | Painel do usuário |
| POST | /logout | Sai da conta |
| GET | /aluno/quiz | Quiz de carreira |
| GET | /estudante/trilhas | Lista trilhas |
| GET | /estudante/trilha/{id} | Missões de uma trilha |
| GET | /estudante/trilha/{id}/missao/{id} | Abre uma missão |

### API REST (JSON)

| Método | Rota | O que faz |
|--------|------|-----------|
| GET | /api/users | Lista usuários |
| GET | /api/users/{id} | Usuário por ID |
| POST | /api/users | Cria usuário |
| PUT | /api/users/{id} | Atualiza usuário |
| DELETE | /api/users/{id} | Deleta usuário |
| GET | /api/trilhas | Lista trilhas |
| GET | /api/trilhas/{id} | Trilha por ID |
| POST | /api/trilhas | Cria trilha |
| GET | /api/trilhas/{id}/missoes | Missões da trilha |
| GET | /api/missoes/{id} | Missão por ID |

---

## Estrutura curta

```
trilhar/
├── backend/app/
│   ├── main.py          # Inicia o servidor
│   ├── database.py      # Banco e tabelas
│   ├── quiz_data.py     # Carreiras, missões e perguntas do quiz
│   ├── models/          # Repositórios (users, trilhas, missoes, etc.)
│   ├── controllers/     # Regras de negócio
│   └── routers/         # Rotas web e API
├── front/
│   ├── static/          # CSS e JS
│   └── templates/       # Páginas HTML
├── data/app.db          # Banco SQLite (criado sozinho)
├── requirements.txt
└── README.md
```

---

## Banco de dados

Criado automaticamente em data/app.db. Principais tabelas: users, sessions, trilhas, missoes, progresso_trilha, resposta_missao.

---

## GitHub

```powershell
git init
git add .
git commit -m "feat: versao inicial do Trilhar"
git remote add origin https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
git branch -M main
git push -u origin main
```

Não commite a pasta .venv/ nem o arquivo data/app.db.

---

## Observações

- O banco é recriado sozinho se não existir
- Se der erro de porta, mate processos antigos: taskkill //F //IM python.exe
- Não commite .venv nem data/app.db
