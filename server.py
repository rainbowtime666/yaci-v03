"""IELTS 背词 · 多用户版后端
- 注册 / 登录（token 认证，演示级安全：sha256 加盐哈希）
- 云端同步：每个用户一份完整学习状态（GET / PUT /api/state）
- 前端静态文件托管在 static/
"""
import sqlite3, uuid, hashlib, os, json, time
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "data.db")
STATIC_DIR = os.path.join(BASE, "static")

app = FastAPI(title="鸭词 Yaci API")


def db():
    c = sqlite3.connect(DB_PATH)
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        pw TEXT NOT NULL,
        token TEXT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS states(
        user_id INTEGER PRIMARY KEY,
        state TEXT NOT NULL,
        updated REAL NOT NULL)""")
    c.commit()
    return c


def hash_pw(u: str, p: str) -> str:
    return hashlib.sha256((u + "::" + p).encode()).hexdigest()


class Auth(BaseModel):
    username: str
    password: str


@app.post("/api/register")
def register(a: Auth):
    if not (3 <= len(a.username) <= 20):
        raise HTTPException(400, "用户名需 3-20 个字符")
    if len(a.password) < 4:
        raise HTTPException(400, "密码至少 4 位")
    c = db()
    try:
        token = uuid.uuid4().hex
        c.execute("INSERT INTO users(username,pw,token) VALUES(?,?,?)",
                  (a.username, hash_pw(a.username, a.password), token))
        c.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400, "该用户名已被注册")
    finally:
        c.close()
    return {"token": token, "username": a.username}


@app.post("/api/login")
def login(a: Auth):
    c = db()
    row = c.execute("SELECT id,token FROM users WHERE username=? AND pw=?",
                    (a.username, hash_pw(a.username, a.password))).fetchone()
    c.close()
    if not row:
        raise HTTPException(401, "用户名或密码错误")
    return {"token": row[1], "username": a.username}


def auth_user(request: Request) -> int:
    tok = request.headers.get("authorization", "").replace("Bearer ", "").strip()
    c = db()
    row = c.execute("SELECT id FROM users WHERE token=?", (tok,)).fetchone()
    c.close()
    if not row:
        raise HTTPException(401, "未登录或登录已失效")
    return row[0]


@app.get("/api/state")
def get_state(request: Request):
    uid = auth_user(request)
    c = db()
    row = c.execute("SELECT state FROM states WHERE user_id=?", (uid,)).fetchone()
    c.close()
    return json.loads(row[0]) if row else {}


@app.put("/api/state")
async def put_state(request: Request):
    uid = auth_user(request)
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "请求体不是合法 JSON")
    if not isinstance(body, dict):
        raise HTTPException(400, "状态必须是 JSON 对象")
    c = db()
    c.execute("""INSERT INTO states(user_id,state,updated) VALUES(?,?,?)
                 ON CONFLICT(user_id) DO UPDATE SET state=excluded.state, updated=excluded.updated""",
              (uid, json.dumps(body, ensure_ascii=False), time.time()))
    c.commit()
    c.close()
    return {"ok": True, "updated": time.time()}


# 静态前端（挂载在最后，避免覆盖 /api 路由）
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
