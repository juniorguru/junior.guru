import pytest

from jg.coop.lib.colors import contrast_ratio, contrast_text_color


@pytest.mark.parametrize(
    "color_1, color_2, expected",
    [
        ("#000000", "#ffffff", 21),
        ("#ffffff", "#000000", 21),
        ("#ffffff", "#ffffff", 1),
    ],
)
def test_contrast_ratio(color_1: str, color_2: str, expected: float):
    assert contrast_ratio(color_1, color_2) == pytest.approx(expected)


@pytest.mark.parametrize(
    "background_color, expected",
    [
        ("#fffa72", "#343434"),  # junior.guru yellow
        ("#ffa81d", "#343434"),  # Coders Lab
        ("#00b4cd", "#343434"),  # ReactGirls
        ("#00386b", "#ffffff"),  # ITnetwork
        ("#1c3997", "#ffffff"),  # Aj Ty v IT
        ("#bb0000", "#ffffff"),  # PrimaKurzy
    ],
)
def test_contrast_text_color(background_color: str, expected: str):
    assert contrast_text_color(background_color) == expected
