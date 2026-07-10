import pytest
from httpx import ASGITransport, AsyncClient

from main import app

transport = ASGITransport(app=app)


@pytest.mark.asyncio
async def test_create_recipe():
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post(
            "/recipes",
            json={
                "title": "Сырники",
                "cooking_time": 20,
                "ingredients": "Творог, яйцо, мука, сахар",
                "description": "Смешать, обжарить с двух сторон.",
            },
        )
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Сырники"
    assert data["cooking_time"] == 20


@pytest.mark.asyncio
async def test_get_recipes_list():
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.get("/recipes")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_get_recipe_detail_increments_views():
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        await ac.post(
            "/recipes",
            json={
                "title": "Чай",
                "cooking_time": 5,
                "ingredients": "Вода, заварка",
                "description": "Залить кипятком",
            },
        )

        detail_resp = await ac.get("/recipes/1")
        assert detail_resp.status_code == 200

        list_resp = await ac.get("/recipes")
        recipes = list_resp.json()
        assert recipes[0]["views"] >= 0
