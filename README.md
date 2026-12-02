# Pokémon API

API REST para gerenciar pokémons (inspirada na PokéAPI), construída com **FastAPI**, **SQLAlchemy 2.0** e **PostgreSQL**, containerizada com **Docker**.

## Tecnologias

- Python 3.12 · FastAPI · Pydantic v2
- SQLAlchemy 2.0 (ORM) · PostgreSQL 16
- Docker e docker-compose
- Pytest + TestClient (banco SQLite em memória nos testes)

## Estrutura do repositório

Todos os arquivos ficam na **raiz** do repositório:

```
.
├── app/
│   ├── main.py          # instancia o FastAPI e cria as tabelas na inicialização
│   ├── config.py        # lê variáveis de ambiente
│   ├── database.py      # engine, sessão e Base
│   ├── models.py        # modelos SQLAlchemy (Pokemon, Type, pokemon_types)
│   ├── schemas.py       # schemas Pydantic (validação e exemplos do Swagger)
│   ├── crud.py          # operações no banco
│   └── routers/pokemons.py
├── tests/
│   ├── conftest.py      # banco SQLite em memória + TestClient
│   └── test_pokemons.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pytest.ini
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

## Como rodar (Docker)

```bash
cp .env.example .env      # ajuste usuário/senha se quiser
docker compose up --build
```

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

Parar mantendo os dados: `docker compose down`
Parar e apagar o banco (volume): `docker compose down -v`

Os dados ficam no volume `pgdata`, então sobrevivem a `docker compose restart` e a `docker compose down` / `up`.

> Se a senha do `.env` tiver caracteres especiais (`@`, `:`, `/`, `#`, `%`), use uma senha só com letras e números, pois ela entra na URL de conexão.

## Variáveis de ambiente

| Variável | Descrição |
|---|---|
| `POSTGRES_USER` | Usuário do PostgreSQL |
| `POSTGRES_PASSWORD` | Senha do PostgreSQL |
| `POSTGRES_DB` | Nome do banco |
| `DATABASE_URL` | Montada pelo `docker-compose.yml` a partir das três acima. Sem ela (execução local), a API usa SQLite em `pokemon.db` |

O `.env` **não** é versionado; use o `.env.example` como referência.

## Testes

Com os serviços de pé:
```bash
docker compose exec api pytest -v
```

Localmente, sem Docker:
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -v
```

Os testes usam SQLite em memória (via `dependency_overrides`), sem tocar no banco real. Cobrem sucesso e erro de cada endpoint, paginação, filtro por tipo, normalização de entradas, rejeição de valores inválidos (nomes em branco, tipos em branco, `null` no PATCH) e a integridade da listagem após uma rejeição.

## Endpoints

| Método | Rota | Descrição | Respostas |
|---|---|---|---|
| POST | `/pokemons` | Cria pokémon | 201, 409, 422 |
| GET | `/pokemons` | Lista (params: `skip`, `limit`, `type`) | 200, 422 |
| GET | `/pokemons/{id}` | Busca por ID | 200, 404, 422 |
| PATCH | `/pokemons/{id}` | Atualização parcial | 200, 404, 409, 422 |
| DELETE | `/pokemons/{id}` | Exclui | 204, 404, 422 |
| GET | `/` | Health check | 200 |

### Regras de validação

- `name` e cada item de `types`: espaços das pontas são removidos e o texto vira minúsculo; valores vazios ou só com espaços retornam **422**. Máximo de 50 caracteres (nome) e 30 (tipo).
- `types`: de 1 a 2 tipos; repetidos são unificados.
- `hp`, `attack`, `defense`, `speed`: inteiros de 1 a 255. `height` e `weight`: maiores que 0.
- **PATCH:** campos **omitidos** não mudam. Campos enviados como `null` retornam **422** e nada é alterado.
- `id` fora do intervalo 1 a 2147483647 retorna **422**.

### Exemplos

Criar:
```bash
curl -X POST http://localhost:8000/pokemons \
  -H "Content-Type: application/json" \
  -d '{"name":"pikachu","hp":35,"attack":55,"defense":40,"speed":90,"height":0.4,"weight":6.0,"types":["electric"]}'
```

Atualizar parcialmente:
```bash
curl -X PATCH http://localhost:8000/pokemons/1 \
  -H "Content-Type: application/json" \
  -d '{"hp":40,"types":["electric","flying"]}'
```

Listar com filtro e paginação:
```bash
curl "http://localhost:8000/pokemons?type=electric&skip=0&limit=10"
```

Excluir:
```bash
curl -X DELETE http://localhost:8000/pokemons/1
```

## Modelo de dados

- `pokemons` (id, name único, hp, attack, defense, speed, height, weight)
- `types` (id, name único)
- `pokemon_types` (associação N:N entre pokémons e tipos)
