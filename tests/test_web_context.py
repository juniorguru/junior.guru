import pytest

from jg.coop.web.context import build_finances_goals, build_love_context


def test_build_love_context_donations_coverage():
    context = build_love_context(
        {"donations": 2100, "memberships": 6000}, 10000, github_sponsors_czk=89
    )

    assert context["donations_coverage_ptc"] == 21


def test_build_love_context_no_cost():
    context = build_love_context({"donations": 2100}, 0, github_sponsors_czk=89)

    assert context["donations_coverage_ptc"] is None


def test_build_love_context_github_sponsors_czk():
    context = build_love_context({}, 10000, github_sponsors_czk=89)

    assert context["github_sponsors_czk"] == 89


def test_build_love_context_donation_amount():
    context = build_love_context({}, 10000, github_sponsors_czk=89)

    assert context["donation_amount_czk"] == 499


def test_build_love_context_qr_svg():
    context = build_love_context({}, 10000, github_sponsors_czk=89)

    assert str(context["donation_qr_svg"]).startswith("<svg ")


def test_build_finances_goals():
    assert build_finances_goals(45000) == [
        {"amount": 40000, "face": "🤨", "progress_ptc": 112, "is_reached": True},
        {"amount": 60000, "face": "😀", "progress_ptc": 75, "is_reached": False},
        {"amount": 80000, "face": "🤩", "progress_ptc": 56, "is_reached": False},
    ]


@pytest.mark.parametrize(
    "profit, progress_ptc, is_reached",
    [(39799, 99, False), (39801, 100, True), (40000, 100, True)],
)
def test_build_finances_goals_reaches_a_goal_by_the_rounded_percentage(
    profit, progress_ptc, is_reached
):
    goal = build_finances_goals(profit)[0]

    assert (goal["progress_ptc"], goal["is_reached"]) == (progress_ptc, is_reached)
