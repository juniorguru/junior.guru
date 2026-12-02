DARK_TEXT_COLOR = "#343434"

LIGHT_TEXT_COLOR = "#ffffff"


def contrast_text_color(background_color: str) -> str:
    """Picks dark or light text, whichever reads better on the given background color"""
    return max(
        [DARK_TEXT_COLOR, LIGHT_TEXT_COLOR],
        key=lambda text_color: contrast_ratio(background_color, text_color),
    )


def contrast_ratio(color_1: str, color_2: str) -> float:
    """Contrast ratio of two hex colors as defined by WCAG, from 1 to 21"""
    lighter, darker = sorted(
        [relative_luminance(color_1), relative_luminance(color_2)], reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


def relative_luminance(color: str) -> float:
    """Relative luminance of a hex color as defined by WCAG, from 0 to 1"""
    red, green, blue = (
        linearize(int(color.lstrip("#")[i : i + 2], 16) / 255) for i in (0, 2, 4)
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def linearize(channel: float) -> float:
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4
