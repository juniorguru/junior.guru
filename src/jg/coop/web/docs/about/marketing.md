---
title: Marketing junior.guru
template: main_about.html
---

{% from 'macros.html' import lead, note with context %}

# Marketing

{% call lead() %}
Co dělá junior.guru v rámci marketingu a jak se mu v tom daří? Týdenní poznámky, sociální sítě, newsletter… K tomu pár grafů se základním měřením výkonnosti jednotlivých kanálů.
{% endcall %}

[TOC]

## Reklama vs. inbound marketing

Od začátku existence si junior.guru nikde nezaplatilo žádnou reklamu. Spoléhá se na vlastní marketingové aktivity a čistě organický dosah.
Je to částečně proto, že Honza v osobním životě reklamu rád nemá a spíš mu vadí.

Za dosavadním úspěchem junior.guru stojí především víra v samonosný obsah užitečný pro společnost, který si pak lidi sdílí dobrovolně.
Tahounem návštěvnosti je tedy [inbound marketing](https://cs.wikipedia.org/wiki/Inbound_marketing).
Obsah ale není tvořen s účelem, aby někoho přilákal, je tvořen primárně proto, aby byl někomu užitečný.

Honza se snaží dávat důraz na základní SEO poučky a vytvářet rychle se načítající webovou stránku, což má Google rád a přivádí potom na web lidi z vyhledávání.

## Otevřenost a Týdenní poznámky

Jednou z [hodnot junior.guru](./mission.md) je otevřenost, díky které existuje celá tato sekce webu, kde jsou transparentně všechny čísla a grafy.
V souladu s otevřeností jsou i pravidelné „týdenní poznámky” na Honzově blogu:

{% for blog_article in blog[:5] %}
-   [{{ blog_article.title }}]({{ blog_article.url }}), {{ '{:%-d.%-m.%Y}'.format(blog_article.published_on) }}
{% endfor %}

Byť primárním záměrem této otevřenosti není marketing, je vedlejším produktem.
Lidé rádi nakukují pod pokličku, projektu potom fandí a šíří o něm povědomí.

Když jeli [trabanti do Afriky](https://www.ceskatelevize.cz/porady/10660318675-trabantem-napric-afrikou/), našlo se ohromné publikum lidí, kteří by tam nikdy nejeli, ale fandili jim a drželi palce, bavilo je sledovat tu cestu a ty obtíže. Taková trochu reality show. Když Honza píše o svém podnikání, lidi si připadají, že jsou součástí toho příběhu, že mají kousek toho (ne)úspěchu.

## Sociální sítě

V roce 2022 [Honzu unavily sociální sítě](https://honzajavorek.cz/blog/moje-nova-strategie-na-socialni-site/) a z většiny odešel.
Aktuálně je aktivní hlavně na LinkedInu a uvažuje o tom, že by víc využíval YouTube.
Nejraději používá [Mastodon]({{ brand.FOUNDER_MASTODON_URL }}), ale spíš pro soukromé než marketingové účely.

- [LinkedIn]({{ brand.FOUNDER_LINKEDIN_URL }})
- [YouTube]({{ brand.YOUTUBE_URL }})
- [Mastodon]({{ brand.FOUNDER_MASTODON_URL }})

Žádnou ucelenou strategii nemá a plácá příspěvky na sítě tak, jak to cítí.
Nemá rád poskakování podle toho, jak algoritmus píská, takže nedbá obecných doporučení a příspěvky hází nepravidelně, podle nálady, ne podle redakčního plánu.

## Newsletter

Dříve existoval newsletter junior.guru, kde se rozesílaly aktuální nabídky práce, postupně i zajímavé tipy.
Ten byl zrušen pro nedostatek sil se mu věnovat a také jako zbytečná duplicita vedle [klubu](../club.md).

Newsletter byl [v jiné podobě obnoven](../news.jinja) během podzimu 2025. Přes [Buttondown](https://buttondown.com/) se posílá shrnutí různých novinek a probíraných témat v klubu.

## Veřejná vystoupení a publikace

Na Honzově webu je [historie všech jeho vystoupení a publikací](https://honzajavorek.cz/#appearances).
Postupně opouští psaní článků nebo přednášení na srazech a oborových konferencích.
Preferuje vystupování v podcastech, rozhovorech a diskuzních panelech.

Oproti psaní článku, které může zabrat i týden, nebo přednášce, která vyžaduje mnoho příprav a stresu, jsou nároky na rozhovor minimální, a přesto má výsledek dosah.

## Sociální sítě a newsletter

Vývoj počtu sledujících na profilech na relevantních sociálních sítích a počtu odběratelů newsletteru.

<div class="chart-scroll"><div class="chart-container"><canvas
    class="chart" width="400" height="300"
    data-chart-type="line"
    data-chart="{{ {
        'labels': charts.followers_breakdown_labels,
        'datasets': [
            {
                'label': 'newsletter',
                'data': charts.followers_breakdown.pop('newsletter'),
                'borderColor': '#02cabb',
                'borderWidth': 2,
            },
            {
                'label': 'LinkedIn',
                'data': charts.followers_breakdown.pop('linkedin'),
                'borderColor': '#0A66C2',
                'borderWidth': 1,
            },
            {
                'label': 'osobní LinkedIn',
                'data': charts.followers_breakdown.pop('linkedin_personal'),
                'borderColor': '#0A66C2',
                'borderWidth': 2,
            },
            {
                'label': 'YouTube',
                'data': charts.followers_breakdown.pop('youtube'),
                'borderColor': '#FF0000',
                'borderWidth': 2,
            },
            {
                'label': 'Instagram',
                'data': charts.followers_breakdown.pop('instagram'),
                'borderColor': '#C13584',
                'borderWidth': 2,
            },
            {
                'label': 'osobní Instagram',
                'data': charts.followers_breakdown.pop('instagram_personal'),
                'borderColor': '#C13584',
                'borderWidth': 1,
            },
            {
                'label': 'Facebook',
                'data': charts.followers_breakdown.pop('facebook'),
                'borderColor': '#0866FF',
                'borderWidth': 1,
            },
            {
                'label': 'osobní Facebook',
                'data': charts.followers_breakdown.pop('facebook_personal'),
                'borderColor': '#0866FF',
                'borderWidth': 1,
            },
            {
                'label': 'osobní GitHub',
                'data': charts.followers_breakdown.pop('github_personal'),
                'borderColor': '#343434',
                'borderWidth': 1,
            },
            {
                'label': 'GitHub',
                'data': charts.followers_breakdown.pop('github'),
                'borderColor': '#343434',
                'borderWidth': 1,
            },
            {
                'label': 'Mastodon',
                'data': charts.followers_breakdown.pop('mastodon'),
                'borderColor': '#563acc',
                'borderWidth': 1,
            }
        ],
    }|tojson|forceescape }}"
    {{ charts.followers_breakdown.keys()|list|assert_empty }}
    data-chart-options="{{ {
        'interaction': {'mode': 'index'},
        'plugins': {'annotation': charts.followers_breakdown_annotations},
    }|tojson|forceescape }}"></canvas></div></div>

## Video kanály

Tentýž graf jako předchozí, akorát pouze s kanály, kam se dávají krátká videa na výšku, to znamená _reels_ nebo _shorts_.

<div class="chart-scroll"><div class="chart-container"><canvas
    class="chart" width="400" height="300"
    data-chart-type="line"
    data-chart="{{ {
        'labels': charts.video_followers_breakdown_labels,
        'datasets': [
            {
                'label': 'YouTube',
                'data': charts.video_followers_breakdown.pop('youtube'),
                'borderColor': '#FF0000',
                'borderWidth': 1,
            },
            {
                'label': 'Instagram',
                'data': charts.video_followers_breakdown.pop('instagram'),
                'borderColor': '#C13584',
                'borderWidth': 1,
            },
            {
                'label': 'Facebook',
                'data': charts.video_followers_breakdown.pop('facebook'),
                'borderColor': '#0866FF',
                'borderWidth': 1,
            },
        ],
    }|tojson|forceescape }}"
    {{ charts.video_followers_breakdown.keys()|list|assert_empty }}
    data-chart-options="{{ {
        'interaction': {'mode': 'index'},
        'plugins': {'annotation': charts.video_followers_breakdown_annotations},
    }|tojson|forceescape }}"></canvas></div></div>

## Výkonnost kanálů podle ankety

Když se někdo registruje do klubu, může v anketě sdělit, kde na junior.guru narazil.
Graf porovnává kolik lidí jednotlivé marketingové kanály přivedly do klubu, a kolik z toho doposud bylo peněz.
Procenta nejsou podíl ze všech příchozích, ale z **{{ charts.total_marketing_breakdown_count }}** lidí, kteří odpověděli na anketu.

<div class="chart-scroll"><div class="chart-container"><canvas
    class="chart" width="400" height="300"
    data-chart-type="bar"
    {% set marketing_keys = charts.total_spend_marketing_breakdown|dictsort(by='value', reverse=true)|map(attribute=0)|list %}
    data-chart="{{ {
        'labels': {
            'other': 'ostatní',
            'courses': 'doporučení z kurzu',
            'search': 'vyhledávání',
            'internet': '„internet“',
            'llm': 'AI asistenti',
            'friend': 'doporučení známého',
            'facebook': 'Facebook',
            'instagram': 'Instagram',
            'tiktok': 'TikTok',
            'podcasts': 'podcasty',
            'linkedin': 'LinkedIn',
            'youtube': 'YouTube',
            'yablko': 'yablko',
            'courses_search': 'vyhledávání recenzí kurzů',
        }|mapping(marketing_keys),
        'datasets': [
            {
                'label': '% členů',
                'data': charts.total_marketing_breakdown|mapping(marketing_keys),
                'backgroundColor': '#1755d1',
            },
            {
                'label': '% peněz',
                'data': charts.total_spend_marketing_breakdown|mapping(marketing_keys),
                'backgroundColor': '#638cdd',
            },
        ],
    }|tojson|forceescape }}"
    data-chart-options="{{ {
        'interaction': {'mode': 'index'},
        'scales': {'y': {'beginAtZero': true}},
    }|tojson|forceescape }}"></canvas></div></div>

## Kdo do klubu přichází

Od prosince 2026 se klub po registraci ptá i na to, co člověka do klubu přivádí.
Graf ukazuje, kolik lidí s jednotlivými odpověďmi přišlo na zkušební období a kolik z nich už za členství zaplatilo.
{% if charts.audience_breakdown_count -%}
Celkem jde o **{{ charts.audience_breakdown_count }}** lidí.

<div class="chart-scroll"><div class="chart-container"><canvas
    class="chart" width="400" height="300"
    data-chart-type="bar"
    data-chart="{{ {
        'labels': {
            'job_seeker': 'učí se a hledají první práci v IT',
            'ai_builder': 'tvoří s AI a chtějí tomu víc rozumět',
            'mentor': 'tvoří dlouho a radí ostatním',
            'other': 'něco jiného',
        }|mapping(charts.audience_breakdown_labels),
        'datasets': [
            {
                'axis': 'y',
                'label': 'zkušební období',
                'data': charts.audience_breakdown.trials,
                'backgroundColor': '#1755d1',
            },
            {
                'axis': 'y',
                'label': 'platící',
                'data': charts.audience_breakdown.payers,
                'backgroundColor': '#638cdd',
            },
        ],
    }|tojson|forceescape }}"
    data-chart-options="{{ {
        'indexAxis': 'y',
        'interaction': {'mode': 'index'},
        'scales': {'x': {'beginAtZero': true, 'ticks': {'precision': 0}}},
    }|tojson|forceescape }}"></canvas></div></div>
{% else %}
  {% call note() -%}
    {{ 'bar-chart'|icon }} Zatím na otázku nikdo neodpověděl.
  {%- endcall %}
{% endif %}

## Výkonnost kanálů podle předchozí stránky

Když se někdo registruje do klubu, systém si uloží [referrer](https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Referer), tzn. z jaké webové stránky přišel.
Graf porovnává kolik lidí jednotlivé marketingové kanály přivedly do klubu, a kolik z toho doposud bylo peněz.
Procenta nejsou podíl ze všech příchozích, ale z **{{ charts.total_referrer_breakdown_count }}** lidí, kteří měli _referrer_ odjinud než z junior.guru.

<div class="chart-scroll"><div class="chart-container"><canvas
    class="chart" width="400" height="300"
    data-chart-type="bar"
    {% set referrer_keys = charts.total_spend_referrer_breakdown|dictsort(by='value', reverse=true)|map(attribute=0)|list %}
    data-chart="{{ {
        'labels': {
            'other': 'ostatní',
            'twitter': 'Twitter',
            'honzajavorek': 'honzajavorek.cz',
            'google': 'Google',
            'facebook': 'Facebook',
            'linkedin': 'LinkedIn',
            'youtube': 'YouTube',
        }|mapping(referrer_keys),
        'datasets': [
            {
                'label': '% členů',
                'data': charts.total_referrer_breakdown|mapping(referrer_keys),
                'backgroundColor': '#1755d1',
            },
            {
                'label': '% peněz',
                'data': charts.total_spend_referrer_breakdown|mapping(referrer_keys),
                'backgroundColor': '#638cdd',
            },
        ],
    }|tojson|forceescape }}"
    data-chart-options="{{ {
        'interaction': {'mode': 'index'},
        'scales': {'y': {'beginAtZero': true}},
    }|tojson|forceescape }}"></canvas></div></div>

## Výkonnost kampaní

Odkazy na klub mohou mít v adrese parametr `utm_source`, podle kterého jde poznat, z jaké kampaně člověk přišel, třeba z kontroly GitHubu nebo z nabídek práce.
Při registraci do klubu si to systém uloží.
Počítají se jen běžné registrace do klubu, ne sponzoři nebo partneři.

První graf ukazuje, kolik lidí jednotlivé kampaně přivedly na zkušební období v každém měsíci.
Díky tomu jde porovnat, jestli nějaká změna na webu přivedla víc lidí než dřív.
Odkazy s označením kampaní přibyly na web až v listopadu 2026, proto graf začíná tam.

{% if charts.campaign_trend -%}
<div class="chart-scroll"><div class="chart-container"><canvas
    class="chart" width="400" height="230"
    data-chart-type="bar"
    data-chart-partial-last
    data-chart="{{ {
        'labels': charts.campaign_trend_labels,
        'datasets': charts.campaign_trend|bar_datasets([
            '#1755d1', '#02cabb', '#dc3545', '#daa520', '#872ec4',
            '#00b7eb', '#108a00', '#df4b25', '#083284', '#a9a9a9',
        ]),
    }|tojson|forceescape }}"
    data-chart-options="{{ {
        'interaction': {'mode': 'index'},
        'scales': {
            'x': {'stacked': true},
            'y': {'stacked': true, 'beginAtZero': true, 'ticks': {'precision': 0}},
        },
        'plugins': {'annotation': charts.campaign_trend_annotations},
    }|tojson|forceescape }}"></canvas></div></div>
{% else %}
  {% call note() -%}
    {{ 'bar-chart'|icon }} Zatím nepřišel do klubu nikdo s označením kampaně.
  {%- endcall %}
{% endif %}

Druhý graf ukazuje, kolik lidí jednotlivé kampaně přivedly na zkušební období do klubu za poslední půlrok a kolik z těch lidí už za členství zaplatilo.
U placení se nedá říct, ve kterém měsíci k němu došlo.
Systém ví jen to, jestli člověk někdy něco zaplatil.
Proto to zůstává jako součet za celé období, ne po měsících.
{% if charts.campaign_breakdown_count -%}
Celkem jde o **{{ charts.campaign_breakdown_count }}** lidí.

<div class="chart-scroll"><div class="chart-container"><canvas
    class="chart" width="400" height="300"
    data-chart-type="bar"
    data-chart="{{ {
        'labels': charts.campaign_breakdown_labels,
        'datasets': [
            {
                'axis': 'y',
                'label': 'zkušební období',
                'data': charts.campaign_breakdown.trials,
                'backgroundColor': '#1755d1',
            },
            {
                'axis': 'y',
                'label': 'platící',
                'data': charts.campaign_breakdown.payers,
                'backgroundColor': '#638cdd',
            },
        ],
    }|tojson|forceescape }}"
    data-chart-options="{{ {
        'indexAxis': 'y',
        'interaction': {'mode': 'index'},
        'scales': {'x': {'beginAtZero': true, 'ticks': {'precision': 0}}},
    }|tojson|forceescape }}"></canvas></div></div>
{% else %}
  {% call note() -%}
    {{ 'bar-chart'|icon }} Za poslední půlrok nepřišel do klubu nikdo s označením kampaně.
  {%- endcall %}
{% endif %}
