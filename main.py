from contextlib import asynccontextmanager
from typing import List

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Mapped, declarative_base, mapped_column

DATABASE_URL = "sqlite+aiosqlite:///./recipes.db"

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
Base = declarative_base()


class Recipe(Base):  # type: ignore
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(nullable=False)
    cooking_time: Mapped[int] = mapped_column(nullable=False)
    ingredients: Mapped[str] = mapped_column(nullable=False)
    description: Mapped[str] = mapped_column(nullable=False)
    views: Mapped[int] = mapped_column(default=0)


class RecipeCreate(BaseModel):
    title: str = Field(..., examples=["Классический борщ"])
    cooking_time: int = Field(..., examples=[120])
    ingredients: str = Field(..., examples=["Свекла, картошка, говядина, капуста"])
    description: str = Field(..., examples=["Сварить бульон, добавить овощи..."])


class RecipeListOut(BaseModel):
    title: str
    views: int
    cooking_time: int

    model_config = {"from_attributes": True}


class RecipeDetailOut(BaseModel):
    title: str
    cooking_time: int
    ingredients: str
    description: str

    model_config = {"from_attributes": True}


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Кулинарная книга", lifespan=lifespan)


async def get_session() -> AsyncSession:  # type: ignore
    async with AsyncSessionLocal() as session:
        yield session


@app.post("/recipes", response_model=RecipeDetailOut, status_code=201)
async def create_recipe(recipe: RecipeCreate, db: AsyncSession = Depends(get_session)):
    new_recipe = Recipe(**recipe.model_dump())
    db.add(new_recipe)
    await db.commit()
    await db.refresh(new_recipe)
    return new_recipe


@app.get("/recipes", response_model=List[RecipeListOut])
async def get_recipes(db: AsyncSession = Depends(get_session)):
    stmt = select(Recipe).order_by(Recipe.views.desc(), Recipe.cooking_time.asc())
    result = await db.execute(stmt)
    return result.scalars().all()


@app.get("/recipes/{recipe_id}", response_model=RecipeDetailOut)
async def get_recipe(recipe_id: int, db: AsyncSession = Depends(get_session)):
    stmt = select(Recipe).where(Recipe.id == recipe_id)
    result = await db.execute(stmt)
    recipe = result.scalars().first()

    if not recipe:
        raise HTTPException(status_code=404, detail="Рецепт не найден")

    recipe.views += 1
    await db.commit()
    await db.refresh(recipe)
    return recipe


from admin import router as admin_router  # noqa: E402  # isort: skip

app.include_router(admin_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
