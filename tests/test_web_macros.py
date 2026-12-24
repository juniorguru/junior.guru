import re
from types import SimpleNamespace

import pytest

from testing_utils import create_template_env


def render_jobs_inline(call: str) -> str:
    """
    Renders given macro call as if it was on the /handbook/candidate/ page
    """
    template = create_template_env().from_string(
        "{% from 'macros.html' import jobs_inline with context %}{{ " + call + " }}"
    )
    job = SimpleNamespace(
        title="Junior Tester",
        company_name="Mergado",
        company_logo_path=None,
        is_submitted=False,
    )
    return template.render(
        jobs=[job, job],
        page=SimpleNamespace(url="handbook/candidate/"),
        pages=[SimpleNamespace(src_path="jobs.jinja", url="jobs/")],
        base_url="../..",
    )


@pytest.mark.parametrize(
    "call, expected",
    [
        ("jobs_inline(jobs, 1)", "../../jobs/"),
        ("jobs_inline(jobs, 1, jobs_url='../../jobs/brno/')", "../../jobs/brno/"),
    ],
)
def test_jobs_inline_links_to_jobs_url(call: str, expected: str):
    html = render_jobs_inline(call)

    # One link for the job, one for the button in the footer
    assert re.findall(r'href="([^"]*)"', html) == [expected, expected]
