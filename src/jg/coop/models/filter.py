"""
Filters offered above catalogs such as jobs or candidates
"""

from enum import StrEnum

from pydantic import BaseModel as PydanticBaseModel, ConfigDict

from jg.coop.models.tag import Tag


class FilterTag(Tag):
    is_fixed: bool = False


class Filter(PydanticBaseModel):
    model_config = ConfigDict(frozen=True)

    type: StrEnum
    heading: str
    icon: str
    tags: list[FilterTag]
    browse_all_text: str | None = None
    browse_all_doc_path: str | None = None

    @property
    def selectable_slugs(self) -> list[str]:
        return [tag.slug for tag in self.tags if not tag.is_fixed]
