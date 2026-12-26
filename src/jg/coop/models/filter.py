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
    filters: Iterable[tuple[StrEnum, str, str]],
    tags_by_type: Mapping[str, Sequence[Tag]],
) -> dict[str, Filter]:
    """
    Offers all given tags of each type, keyed by tag type

    Each filter is a tag type, heading, and icon.
    """
    return {
        str(type): Filter(
            type=type,
            heading=heading,
            icon=icon,
            tags=[
                FilterTag(slug=tag.slug, type=tag.type)
                for tag in tags_by_type.get(type, [])
            ],
        )
        for type, heading, icon in filters
    }
