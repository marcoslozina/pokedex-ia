import httpx

from tests.conftest import RAW_PIKACHU


async def test_second_request_for_same_pokemon_hits_cache_not_pokeapi(client, mocked_pokeapi):
    route = mocked_pokeapi.get("/pokemon/pikachu").mock(
        return_value=httpx.Response(200, json=RAW_PIKACHU)
    )

    first = await client.get("/pokemon/pikachu")
    second = await client.get("/pokemon/pikachu")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()
    assert route.call_count == 1


async def test_cache_is_per_pokemon_not_global(client, mocked_pokeapi):
    mocked_pokeapi.get("/pokemon/pikachu").mock(
        return_value=httpx.Response(200, json=RAW_PIKACHU)
    )
    raw_bulbasaur = {**RAW_PIKACHU, "id": 1, "name": "bulbasaur"}
    bulbasaur_route = mocked_pokeapi.get("/pokemon/bulbasaur").mock(
        return_value=httpx.Response(200, json=raw_bulbasaur)
    )

    await client.get("/pokemon/pikachu")
    response = await client.get("/pokemon/bulbasaur")

    assert response.status_code == 200
    assert response.json()["name"] == "bulbasaur"
    assert bulbasaur_route.call_count == 1
