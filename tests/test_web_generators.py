from jg.coop.models.jobs_listing import JobsListingPage
from jg.coop.web.generators import build_listing_meta, build_student_pass_meta


def test_build_listing_meta():
    base_meta = {"title": "Jobs", "description": "All jobs", "template": "x.html"}
    listing = JobsListingPage(
        slug="brno", title="Práce v IT, Brno", description="Jaké nabízí Brno?"
    )

    assert build_listing_meta(base_meta, listing) == {
        "title": "Práce v IT, Brno",
        "description": "Jaké nabízí Brno?",
        "template": "x.html",
        "jobs_listing_slug": "brno",
    }


def test_build_student_pass_meta_keeps_name_on_one_line_in_thumbnail():
    meta = build_student_pass_meta(
        "Aj Ty v IT", "ajtyvit", "logos/ajtyvit.svg", "#1c3997"
    )

    assert meta["thumbnail_lead"].startswith(
        "Studuješ s\u00a0Aj\u00a0Ty\u00a0v\u00a0IT?\n"
    )


def test_build_student_pass_meta():
    assert build_student_pass_meta(
        "Czechitas", "czechitas", "logos/czechitas.svg", "#eb008b"
    ) == {
        "title": "Studuješ s\u00a0Czechitas? Máš měsíc v\u00a0klubu zdarma",
        "description": (
            "Studenti Czechitas mají v\u00a0klubu junior.guru 6\u00a0týdnů bez placení: "
            "kromě dvou týdnů na\u00a0vyzkoušení ještě měsíc navíc. Kartu nezadáváš."
        ),
        "thumbnail_title": "Měsíc v\u00a0klubu zdarma!",
        "thumbnail_lead": (
            "Studuješ s\u00a0Czechitas?\n"
            "Klub na\u00a0junior.guru máš na\u00a06\u00a0týdnů bez placení"
        ),
        "thumbnail_subheading": None,
        "thumbnail_image_path": "logos/czechitas.svg",
        "thumbnail_image_fit": "contain",
        "thumbnail_logo_path": "logo-bg.svg",
        "thumbnail_background_color": "#eb008b",
        "thumbnail_button_link": None,
        "course_provider_slug": "czechitas",
        "template": "main_club.html",
        "noindex": True,
    }
