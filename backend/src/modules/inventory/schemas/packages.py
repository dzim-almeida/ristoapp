"""Requests of the package routes (Inventory 04 §4.7). PackageOut stays in schemas/items.py,
inside ItemOut: this file imports from there, never the other way around."""

from typing import Self

from pydantic import BaseModel, ConfigDict, StrictBool, model_validator

from src.modules.inventory.schemas.items import PackageName, UnitQuantity


class CreatePackageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PackageName
    factor: UnitQuantity


class UpdatePackageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PackageName | None = None
    factor: UnitQuantity | None = None

    @model_validator(mode="after")
    def at_least_one(self) -> Self:
        if not self.model_fields_set:
            raise ValueError("Informe o nome ou o fator da embalagem.")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("O nome e o fator da embalagem não podem ficar vazios.")
        return self


class UpdatePackageStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: StrictBool
