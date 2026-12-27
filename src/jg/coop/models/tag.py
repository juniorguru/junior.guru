"""
Tags of catalog items such as jobs or candidates
"""

import itertools
from collections.abc import Iterable
from enum import StrEnum
from operator import attrgetter

from pydantic import BaseModel as PydanticBaseModel, ConfigDict


class Tag(PydanticBaseModel):
    model_config = ConfigDict(frozen=True)

    slug: str
    type: StrEnum

    @property
    def name(self) -> str:
        return f"#{self.slug}"


def group_tags_by_type(tags: Iterable[Tag]) -> dict[str, list[Tag]]:
    """
    Maps each tag type to given tags of that type, keeping their order
    """
    tags = sorted(tags, key=attrgetter("type"))
    return {
        str(type): list(tags)
        for type, tags in itertools.groupby(tags, key=attrgetter("type"))
    }
