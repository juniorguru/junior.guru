from enum import StrEnum, auto

from jg.coop.models.filter import Filter, FilterTag


class KindType(StrEnum):
    COLOR = auto()


def create_filter(*tags: FilterTag) -> Filter:
    return Filter(type=KindType.COLOR, heading="Barva", icon="palette", tags=list(tags))


def test_filter_tag_name():
    assert FilterTag(slug="red", type=KindType.COLOR).name == "#red"


def test_filter_keeps_enum_member_of_its_type():
    assert create_filter().type is KindType.COLOR


def test_filter_selectable_slugs_skip_fixed_tags():
    filter = create_filter(
        FilterTag(slug="red", type=KindType.COLOR, is_fixed=True),
        FilterTag(slug="blue", type=KindType.COLOR),
    )

    assert filter.selectable_slugs == ["blue"]
