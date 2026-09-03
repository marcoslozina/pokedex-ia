import httpx

from tests.conftest import RAW_PIKACHU


async def test_get_pokemon_success(client, mocked_pokeapi):
    mocked_pokeapi.get("/pokemon/pikachu").mock(
        return_value=httpx.Response(200, json=RAW_PIKACHU)
    )

    response = await client.get("/pokemon/pikachu")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 25
    assert body["name"] == "pikachu"
    assert body["types"] == ["electric"]
    assert body["abilities"] == ["static", "lightning-rod"]
    assert body["stats"] == {
        "hp": 35,
        "attack": 55,
        "defense": 40,
        "special_attack": 50,
        "special_defense": 50,
        "speed": 90,
    }


async def test_get_pokemon_not_found(client, mocked_pokeapi):
    mocked_pokeapi.get("/pokemon/no-existe").mock(
        return_value=httpx.Response(404, text="Not Found")
    )

    response = await client.get("/pokemon/no-existe")

    assert response.status_code == 404
    assert response.json() == {"detail": "Pokemon 'no-existe' not found"}


async def test_get_pokemon_upstream_down(client, mocked_pokeapi):
    mocked_pokeapi.get("/pokemon/pikachu").mock(
        side_effect=httpx.ConnectTimeout("boom")
    )

    response = await client.get("/pokemon/pikachu")

    assert response.status_code == 502
    assert "PokeAPI" in response.json()["detail"]
