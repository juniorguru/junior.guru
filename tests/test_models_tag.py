from enum import StrEnum, auto

from jg.coop.models.tag import Tag, group_tags_by_type


class KindType(StrEnum):
    COLOR = auto()
    SHAPE = auto()


def test_tag_name():
    assert Tag(slug="red", type=KindType.COLOR).name == "#red"


def test_group_tags_by_type():
    tags = [
        Tag(slug="red", type=KindType.COLOR),
        Tag(slug="square", type=KindType.SHAPE),
        Tag(slug="blue", type=KindType.COLOR),
    ]

    assert group_tags_by_type(reversed(tags)) == {
        "color": [tags[2], tags[0]],
        "shape": [tags[1]],
    }
