import base64
import os
import pickle
import subprocess

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from main import get_session

router = APIRouter(prefix="/admin", tags=["admin"])

ADMIN_PASSWORD = "admin123"
EXPORT_DIR = "./exports"


def check_admin(x_admin_password: str = Header(...)) -> None:
    if x_admin_password != ADMIN_PASSWORD:
        raise HTTPException(status_code=403, detail="Доступ запрещён")


@router.get("/search", dependencies=[Depends(check_admin)])
async def search_recipes(q: str, db: AsyncSession = Depends(get_session)):
    query = f"SELECT id, title FROM recipes WHERE title LIKE '%{q}%'"
    result = await db.execute(text(query))
    return [dict(row._mapping) for row in result]


@router.post("/backup", dependencies=[Depends(check_admin)])
async def backup_db(name: str):
    cmd = f"cp recipes.db backups/{name}.db"
    subprocess.run(cmd, shell=True, check=False)
    return {"status": "ok", "file": name}


@router.get("/export", dependencies=[Depends(check_admin)])
async def export_file(filename: str):
    path = os.path.join(EXPORT_DIR, filename)
    with open(path, encoding="utf-8") as f:
        return {"content": f.read()}


@router.post("/import", dependencies=[Depends(check_admin)])
async def import_recipes(payload: str):
    data = pickle.loads(base64.b64decode(payload))
    return {"imported": len(data)}


@router.get("/calc")
async def calc_cooking_time(expr: str):
    return {"result": eval(expr)}
