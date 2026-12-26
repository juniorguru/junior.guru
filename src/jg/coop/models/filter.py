"""
Filters offered above catalogs such as jobs or candidates
"""

from collections.abc import Iterable, Mapping, Sequence
from enum import StrEnum

from pydantic import BaseModel as PydanticBaseModel, ConfigDict

from jg.coop.models.tag import Tag


class FilterTag(Tag):
    is_fixed: bool = False


class BrowseAllLink(PydanticBaseModel):
    """Link to a page where all tags of a filter can be browsed"""

    model_config = ConfigDict(frozen=True)

    text: str
    doc_path: str


class FilterDefinition(PydanticBaseModel):
    """Which tags a filter offers and how it looks"""

    model_config = ConfigDict(frozen=True)

    type: StrEnum
    heading: str
    icon: str
    browse_all_text: str | None = None


class Filter(PydanticBaseModel):
    model_config = ConfigDict(frozen=True)

    type: StrEnum
    heading: str
    icon: str
    tags: list[FilterTag]
    browse_all: BrowseAllLink | None = None

    @property
    def selectable_slugs(self) -> list[str]:
        return [tag.slug for tag in self.tags if not tag.is_fixed]


def get_filters(
    definitions: Iterable[FilterDefinition],
    tags_by_type: Mapping[str, Sequence[Tag]],
) -> dict[str, Filter]:
    """Offers all given tags of each type, keyed by tag type"""
    return {
        str(definition.type): Filter(
            type=definition.type,
            heading=definition.heading,
            icon=definition.icon,
            tags=[
                FilterTag(slug=tag.slug, type=tag.type)
                for tag in tags_by_type.get(definition.type, [])
            ],
        )
        for definition in definitions
    }
