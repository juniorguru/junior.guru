from web.conftest import compile_template


def test_templates_share_an_environment_and_keep_render_data_separate() -> None:
    first = compile_template("Hello {{ name }}")
    second = compile_template("Hello {{ name }}")
    other = compile_template("Bye {{ name }}")

    assert first is second
    assert first.environment is other.environment
    assert first.render(name="Ada") == "Hello Ada"
    assert second.render(name="Lin") == "Hello Lin"
    assert other.render(name="Ada") == "Bye Ada"
