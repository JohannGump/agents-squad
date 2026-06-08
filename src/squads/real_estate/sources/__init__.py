from __future__ import annotations

import abc
from typing import Any

from squads.real_estate.schemas import RealEstateListing, RealEstateSearchCriteria


class BaseRealEstateSource(abc.ABC):
    def __init__(self, name: str, description: str) -> None:
        self.name = name
        self.description = description

    @abc.abstractmethod
    async def search(
        self,
        criteria: RealEstateSearchCriteria,
    ) -> list[RealEstateListing]:
        ...
