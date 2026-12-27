from enum import StrEnum, auto

from jg.coop.models.filter import (
    Filter,
    FilterDefinition,
    FilterTag,
    get_filters,
)
from jg.coop.models.tag import Tag


class KindType(StrEnum):
    COLOR = auto()


def create_filter(*tags: FilterTag) -> Filter:
    return Filter(type=KindType.COLOR, heading="Barva", icon="palette", tags=list(tags))


def test_filter_selectable_slugs_skip_fixed_tags():
    filter = create_filter(
        FilterTag(slug="red", type=KindType.COLOR, is_fixed=True),
        FilterTag(slug="blue", type=KindType.COLOR),
    )

    assert filter.selectable_slugs == ["blue"]


COLOR_FILTER = FilterDefinition(type=KindType.COLOR, heading="Barva", icon="palette")


def test_get_filters():
    filters = get_filters(
        [COLOR_FILTER],
        {"color": [Tag(slug="red", type=KindType.COLOR)]},
    )

    assert filters == {
        "color": create_filter(FilterTag(slug="red", type=KindType.COLOR))
    }


def test_get_filters_without_tags():
    filters = get_filters([COLOR_FILTER], {})

    assert filters["color"].tags == []
