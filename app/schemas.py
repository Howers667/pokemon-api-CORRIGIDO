from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

# Normaliza (remove espaços das pontas, minúsculas) ANTES de validar o tamanho.
# Assim "   " vira "" e é rejeitado com 422, em vez de chegar ao banco.
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=50)
]
TypeName = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=30)
]


def _dedup(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


class PokemonBase(BaseModel):
    name: Name = Field(..., examples=["pikachu"])
    hp: int = Field(..., ge=1, le=255, examples=[35])
    attack: int = Field(..., ge=1, le=255, examples=[55])
    defense: int = Field(..., ge=1, le=255, examples=[40])
    speed: int = Field(..., ge=1, le=255, examples=[90])
    height: float = Field(..., gt=0, description="Altura em metros", examples=[0.4])
    weight: float = Field(..., gt=0, description="Peso em quilos", examples=[6.0])
    types: list[TypeName] = Field(
        ..., min_length=1, max_length=2, description="De 1 a 2 tipos", examples=[["electric"]]
    )

    @field_validator("types")
    @classmethod
    def dedup_types(cls, v: list[str]) -> list[str]:
        return _dedup(v)


class PokemonCreate(PokemonBase):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "name": "pikachu",
                    "hp": 35,
                    "attack": 55,
                    "defense": 40,
                    "speed": 90,
                    "height": 0.4,
                    "weight": 6.0,
                    "types": ["electric"],
                }
            ]
        }
    )


class PokemonUpdate(BaseModel):
    """Atualização parcial.

    Campos **omitidos** não são alterados. Campos enviados com `null` são
    rejeitados (422), pois nenhum campo do pokémon aceita valor nulo.
    """

    name: Name | None = Field(None, examples=["raichu"])
    hp: int | None = Field(None, ge=1, le=255, examples=[40])
    attack: int | None = Field(None, ge=1, le=255, examples=[60])
    defense: int | None = Field(None, ge=1, le=255, examples=[45])
    speed: int | None = Field(None, ge=1, le=255, examples=[95])
    height: float | None = Field(None, gt=0, examples=[0.8])
    weight: float | None = Field(None, gt=0, examples=[30.0])
    types: list[TypeName] | None = Field(
        None, min_length=1, max_length=2, examples=[["electric", "flying"]]
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {"hp": 40},
                {"name": "raichu", "attack": 90, "types": ["electric"]},
            ]
        }
    )

    @field_validator("types")
    @classmethod
    def dedup_types(cls, v):
        return _dedup(v) if v is not None else v

    @model_validator(mode="after")
    def reject_explicit_nulls(self):
        # Diferencia "campo omitido" (ok) de "campo enviado como null" (inválido)
        nulls = sorted(f for f in self.model_fields_set if getattr(self, f) is None)
        if nulls:
            raise ValueError(
                f"Campos não aceitam null: {', '.join(nulls)}. "
                "Omita o campo para não alterá-lo."
            )
        return self


class PokemonResponse(PokemonBase):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(..., examples=[25])

    @field_validator("types", mode="before")
    @classmethod
    def types_to_names(cls, v):
        # Converte objetos Type do SQLAlchemy em lista de nomes
        return [t.name if hasattr(t, "name") else t for t in v]
