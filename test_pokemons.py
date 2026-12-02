import pytest


def test_health(client):
    assert client.get("/").json() == {"status": "ok"}


# ---------- CREATE ----------
def test_create_pokemon(client, pikachu):
    r = client.post("/pokemons", json=pikachu)
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1
    assert body["name"] == "pikachu"  # normalizado para minúsculas
    assert body["types"] == ["electric"]


def test_create_duplicate_returns_409(client, pikachu):
    client.post("/pokemons", json=pikachu)
    r = client.post("/pokemons", json=pikachu)
    assert r.status_code == 409


def test_create_invalid_payload_returns_422(client, pikachu):
    pikachu["hp"] = -5
    assert client.post("/pokemons", json=pikachu).status_code == 422


def test_create_without_types_returns_422(client, pikachu):
    pikachu["types"] = []
    assert client.post("/pokemons", json=pikachu).status_code == 422


def test_create_reuses_existing_type(client, pikachu):
    client.post("/pokemons", json=pikachu)
    raichu = {**pikachu, "name": "raichu"}
    assert client.post("/pokemons", json=raichu).status_code == 201


# ---------- READ ----------
def test_list_empty(client):
    r = client.get("/pokemons")
    assert r.status_code == 200
    assert r.json() == []


def test_list_pagination(client, pikachu):
    for i in range(5):
        client.post("/pokemons", json={**pikachu, "name": f"poke{i}"})
    r = client.get("/pokemons", params={"skip": 1, "limit": 2})
    assert [p["name"] for p in r.json()] == ["poke1", "poke2"]


def test_list_filter_by_type(client, pikachu):
    client.post("/pokemons", json=pikachu)
    charmander = {**pikachu, "name": "charmander", "types": ["fire"]}
    client.post("/pokemons", json=charmander)
    r = client.get("/pokemons", params={"type": "fire"})
    assert [p["name"] for p in r.json()] == ["charmander"]


def test_get_pokemon(client, pikachu):
    created = client.post("/pokemons", json=pikachu).json()
    r = client.get(f"/pokemons/{created['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "pikachu"


def test_get_not_found(client):
    assert client.get("/pokemons/999").status_code == 404


# ---------- UPDATE ----------
def test_update_partial(client, pikachu):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    r = client.patch(f"/pokemons/{pid}", json={"hp": 40, "types": ["electric", "flying"]})
    assert r.status_code == 200
    body = r.json()
    assert body["hp"] == 40
    assert body["attack"] == 55  # não alterado
    assert body["types"] == ["electric", "flying"]


def test_update_not_found(client):
    assert client.patch("/pokemons/999", json={"hp": 10}).status_code == 404


def test_update_to_duplicate_name_returns_409(client, pikachu):
    client.post("/pokemons", json=pikachu)
    other = client.post("/pokemons", json={**pikachu, "name": "raichu"}).json()
    r = client.patch(f"/pokemons/{other['id']}", json={"name": "pikachu"})
    assert r.status_code == 409


def test_update_invalid_value_returns_422(client, pikachu):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    assert client.patch(f"/pokemons/{pid}", json={"hp": 0}).status_code == 422


# ---------- DELETE ----------
def test_delete(client, pikachu):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    assert client.delete(f"/pokemons/{pid}").status_code == 204
    assert client.get(f"/pokemons/{pid}").status_code == 404


def test_delete_not_found(client):
    assert client.delete("/pokemons/999").status_code == 404


# ================= VALIDAÇÃO: entradas inválidas =================
def _assert_listing_ok(client, expected_names):
    """Após uma rejeição, a listagem deve continuar funcionando e sem lixo."""
    r = client.get("/pokemons")
    assert r.status_code == 200
    assert [p["name"] for p in r.json()] == expected_names


@pytest.mark.parametrize("bad_name", ["", " ", "     ", "\t\n"])
def test_create_blank_name_returns_422(client, pikachu, bad_name):
    pikachu["name"] = bad_name
    r = client.post("/pokemons", json=pikachu)
    assert r.status_code == 422
    _assert_listing_ok(client, [])


@pytest.mark.parametrize("bad_types", [["  "], [""], ["fire", "  "], ["x" * 31]])
def test_create_blank_or_invalid_types_returns_422(client, pikachu, bad_types):
    pikachu["types"] = bad_types
    r = client.post("/pokemons", json=pikachu)
    assert r.status_code == 422
    _assert_listing_ok(client, [])


def test_rejected_create_does_not_break_existing_data(client, pikachu):
    client.post("/pokemons", json=pikachu)
    assert client.post("/pokemons", json={**pikachu, "name": "   "}).status_code == 422
    assert client.post("/pokemons", json={**pikachu, "name": "x", "types": ["  "]}).status_code == 422
    _assert_listing_ok(client, ["pikachu"])
    assert client.get("/pokemons/1").json()["types"] == ["electric"]


def test_create_normalizes_whitespace_and_duplicate_types(client, pikachu):
    pikachu["name"] = "  Pikachu  "
    pikachu["types"] = [" Electric ", "electric"]
    body = client.post("/pokemons", json=pikachu).json()
    assert body["name"] == "pikachu"
    assert body["types"] == ["electric"]


def test_get_huge_id_returns_422_not_500(client):
    assert client.get("/pokemons/99999999999999").status_code == 422
    assert client.get("/pokemons/0").status_code == 422


# ================= VALIDAÇÃO: PATCH com null / vazio =================
@pytest.mark.parametrize(
    "payload",
    [{"name": None}, {"hp": None}, {"types": None}, {"height": None}, {"hp": 50, "name": None}],
)
def test_patch_null_returns_422_and_preserves_data(client, pikachu, payload):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    r = client.patch(f"/pokemons/{pid}", json=payload)
    assert r.status_code == 422
    # nada foi alterado, nem o campo válido enviado junto
    got = client.get(f"/pokemons/{pid}").json()
    assert got["name"] == "pikachu"
    assert got["hp"] == 35
    assert got["types"] == ["electric"]
    _assert_listing_ok(client, ["pikachu"])


@pytest.mark.parametrize("payload", [{"name": "   "}, {"types": ["  "]}, {"types": []}])
def test_patch_blank_values_return_422_and_preserve_data(client, pikachu, payload):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    assert client.patch(f"/pokemons/{pid}", json=payload).status_code == 422
    got = client.get(f"/pokemons/{pid}").json()
    assert got["name"] == "pikachu" and got["types"] == ["electric"]
    _assert_listing_ok(client, ["pikachu"])


def test_patch_omitted_fields_are_preserved(client, pikachu):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    r = client.patch(f"/pokemons/{pid}", json={"speed": 100})
    assert r.status_code == 200
    body = r.json()
    assert body["speed"] == 100
    assert (body["name"], body["hp"], body["types"]) == ("pikachu", 35, ["electric"])


def test_patch_empty_body_is_noop(client, pikachu):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    r = client.patch(f"/pokemons/{pid}", json={})
    assert r.status_code == 200
    assert r.json()["name"] == "pikachu"


def test_patch_rename_keeps_listing_working(client, pikachu):
    pid = client.post("/pokemons", json=pikachu).json()["id"]
    assert client.patch(f"/pokemons/{pid}", json={"name": " Raichu "}).json()["name"] == "raichu"
    _assert_listing_ok(client, ["raichu"])


def test_openapi_documents_update_examples(client):
    schema = client.get("/openapi.json").json()
    update = schema["components"]["schemas"]["PokemonUpdate"]
    assert update["examples"]
    assert update["properties"]["hp"]["examples"] == [40]
