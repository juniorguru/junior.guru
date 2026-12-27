---
title: Inspirativní příběhy
description: Příběhy těch, kdo se rekvalifikovali do IT, nebo jim nějak programování pomáhá
template: main_subnav.html
---

{% from 'macros.html' import blockquote_avatar, lead, link_card with context %}

# Příběhy

{% call lead() %}
Inspirativní příbehy lidí jako ty, kteří se bez předchozí znalosti naučili programovat, programování jim v něčem pomohlo, nebo si v IT dokonce našli i práci.
{% endcall %}

## Příběhy z junior.guru

Děláme rozhovory s členy zdejšího [klubu](club.md).
Cílem je nejen ilustrovat hodnotu klubu pro juniory, ale taky snaha popsat cestu do IT co nejautentičtějším způsobem.

Co pro ně bylo těžké a nedařilo se to?
Kdy chtěli všeho vzdát a jen brečet v koutě?
Jak to nakonec překonali?
Co by poradili ostatním?
Nejen že se nebojíme o nepříjemnostech psát, my se na ně přímo ptáme!

<div class="link-cards link-cards-compact">
{% for story_page in stories_pages %}
  {{
    link_card(
      story_page.title,
      pages|docs_url(story_page.src_uri)|url,
      caption=story_page.meta['interviewee'],
      thumbnail_url='static/' + story_page.meta['interviewee_avatar_path'],
    )
  }}
{% endfor %}
</div>

## Inspiruj se

Jako **inspirace a motivace** jsou příběhy fajn.
A je důležité, abychom je měli.
Když malá holka uvidí úspěšné vědkyně a programátorky, nenechá si namluvit, že holky do IT nepatří.
Když si Rom všimne, že jinému se povedlo programování vystudovat, nebude mu už hlas v hlavě říkat: „Ty na to nemáš, žádný jiný Rom to nedokázal“.
To samé horník, když ve filmu uvidí [Tomáše Hisema](#z-hornika-programatorem).

{% call blockquote_avatar(
  'Studie zjistila, že ihned po zhlédnutí inspirativních dokumentů – a pozoruhodně i o pět let později – byly aspirace a optimismus o lepší budoucnosti mnohem vyšší než v kontrolní skupině.',
  'petr-houdek.jpg',
  'Petr Houdek'
) %}
  Petr Houdek, behaviorální ekonom, v článku [Co sledujete v televizi?](https://houdekpetr.blogspot.com/2024/02/co-sledujete-v-televizi.html)
{% endcall %}

## Nesrovnávej se

Snadno se však stane, že se s příběhy začneš **srovnávat**.
Nedělej to, pro tvou psychiku je to strašně nezdravé.
**Srovnávej se pouze se sebou a svými předešlými výkony.**

Úkolem příběhů není ukázat, že všichni to budou mít takto snadné, ale zafungovat jako vzor, že něco jde.
Že pro určitou skupinu lidí není vyloučeno něco dokázat, a že existují různé cesty, jak k tomu dojít.

Většině příběhů ale chybí informace o tom, co proběhlo v zákulisí.
Někdo se čtyřmi dětmi změní kariéru, jenže se už nikde nedočteš, že má prarodiče v bytě naproti a každý den jim hlídají.
Každý má zcela jiné výchozí podmínky a i když jsou navenek zdánlivě podobné, většinou prostě stejné nejsou a fakt nemá smysl se srovnávat a bičovat se za to, že někdo něco dokázal a já (ještě) ne.

{% call blockquote_avatar(
  'Poutavě odvyprávěné příběhy slavných lidí nebo třeba obětí zločinů a katastrof vynechávají řadu informací a záměrně nebo mimoděk manipulují s publikem, což sice vede k větší atraktivitě a přístupnosti, ale také to snižuje důvěryhodnost sdělení.',
  'matous-hrdina.jpg',
  'Matouš Hrdina'
) %}
  Matouš Hrdina, ve [vydání newsletteru Pod čarou o storytellingu](https://www.seznamzpravy.cz/clanek/kultura-pod-carou-kazdy-pribeh-je-lez-neprehanejme-to-s-jejich-vypravenim-208049)
{% endcall %}

Aby příběhy inspirovaly a někdo se o ně zajímal, musí být výsledkem [storytellingu](https://en.wikipedia.org/wiki/Storytelling), [cherry pickingu](https://en.wikipedia.org/wiki/Cherry_picking) a [survivorship biasu](https://en.wikipedia.org/wiki/Survivorship_bias).
James Bond se taky nikdy nejde ve filmu vyčůrat.
Pokud to není důležité pro příběh, je zbytečné to sdělovat.
Že někdo probrečel večery s hlavou v dlaních možná důležité pro příběh je, ale zase by se to moc nevyjímalo v _success story_ na stránkách kurzu.
A možná to ten člověk ani nechce takto sdílet, je to osobní.

Je to tedy na tobě.
Stejně jako při scrollování na instáči, kde mají všichni nejlepší dovolenou a nejlepší zadek.
Inspirovat se kam zajet na dovolenou? Jasně!
Ale uvědomovat si, že možná měli v kuchyni šváby, možná se pohádali, možná mají jiné geny, bohaté rodiče, a možná je to fotka z vhodně vybraného úhlu.

Pokud víš, že se s druhými srovnávat nemáš, ale stejně si neumíš pomoci, projdi si kapitolu [Psychika na cestě do IT](handbook/mental-health.md).

## Návody na úspěch

K tématu inspirativních příběhů se váže i téma „zaručených návodů na úspěch“.
Často se vyzdvihují určité vypozorované podmínky, nebo rysy, které spojují úspěšné lidi.
Každý už nejspíš slyšel o tom, jak jsou nejúspěšnějšími podnikateli ti, kteří ani nedostudovali.
No a prý když to uděláme stejně, máme vyšší šanci dostat se tam, kam si přejeme.

Tak jednoduché to ale není. Znaky, které najdeme u úspěšných, můžeme stejně snadno najít i u neúspěšných. Tento přelud [hezky popsal](https://houdekpetr.blogspot.com/2024/07/prelud-uspechu.html) ve svém článku behaviorální ekonom Petr Houdek.

{% call blockquote_avatar(
  'Ve skutečnosti nedostudovaní nejsou disproporčně častěji miliardáři, spíš jsou nezaměstnanými… Podobně rady nehádat se v manželství ignorují příklady párů, které se také nehádaly, ale přesto se rozešly nebo nebyly nikdy šťastné… Zkrátka, z úspěchů lze velmi snadno vybrat určitý rys, ale to neznamená, že je tento rys skutečně klíčový pro úspěch.',
  'petr-houdek.jpg',
  'Petr Houdek'
) %}
  Petr Houdek, behaviorální ekonom, v článku [Přelud úspěchu](https://houdekpetr.blogspot.com/2024/07/prelud-uspechu.html)
{% endcall %}

## Z horníka programátorem

V roce 2020 vznikl o rekvalifikaci do IT český film [Nová šichta](https://www.csfd.cz/film/892942-nova-sichta/).
Dokument sleduje Tomáše, který se rozhodl stát se programátorem po tom, co strávil 25 let pod zemí jako horník na Ostravsku.
Film realisticky popisuje nejen úspěchy, ale i těžkosti celé Tomášovy cesty.
Jak přesně rekfalifikační program probíhal a kolik horníků se dostalo do IT [zjišťovali v listopadu 2023 datoví novináři z ČRo](https://www.irozhlas.cz/zpravy-domov/okd-rekvalifikace-horniku-programatori-ridici-data_2311030620_fil).

<div class="link-cards">
  {{ link_card(
    'Nová šichta na KVIFF.TV',
    'https://kviff.tv/katalog/nova-sichta',
    'Tady si můžeš film legálně pustit, nebo i stáhnout.',
    badge_icon='play-circle-fill',
    badge_text='89 Kč',
  ) }}

  {{ link_card(
    'Nová šichta na dafilms.cz',
    'https://dafilms.cz/film/12793-nova-sichta',
    'Tady si můžeš film legálně pustit, nebo i stáhnout.',
    badge_icon='play-circle-fill',
    badge_text='80 Kč',
  ) }}

  {{ link_card(
    'Rozhovor v DVTV',
    'https://video.aktualne.cz/dvtv/z-hornika-programatorem-uz-jsem-to-vzdaval-narazel-jsem-na-n/r~fbb04576cfa811ebbc3f0cc47ab5f122/',
    'Tomáš Hisem a režisér Jindřich Andrš u Martina Veselovského.',
  ) }}
</div>

## Příběhy odjinud

Sbíráme je z různých koutů českého a slovenského internetu, stejně jako když v 19. století zapisovali Němcová s Erbenem lidovou slovesnost.

Víš o dalších?
Tipy můžeš poslat na [{{ brand.CONTACT_EMAIL }}](mailto:{{ brand.CONTACT_EMAIL }}).
Jedinou podmínkou je, že musí být publikovány na „neutrální půdě“.
Každá vzdělávací agentura si dává na web _success stories_, které ukazují, jak jsou jejich kurzy úžasné a absolventi úspěšní.
Záměrem tohoto seznamu je vytvářet nezávislou protiváhu a ukazovat, že:

-   Programování se lze učit i jinde než v kurzu.
-   Ne vždy je vše sluníčkové.
    Ne vždy to skončí tak, jak si člověk naplánuje.
    Ne vždy to zvládne sám a levou zadní.
-   Cesta většiny lidí je spletitá.
    Zkouší různé způsoby studia, různé kurzy, různé materiály.
-   Programování je obecná, užitečná dovednost, která se hodí i pokud se člověk neplánuje rekvalifikovat do IT.

<div class="link-cards link-cards-compact">
{% for external_story in external_stories_links %}
  {{
    link_card(
      external_story.title,
      external_story.url,
      caption=external_story.name,
      thumbnail_url='static/' + external_story.image_path,
      badge_icon='globe2',
      badge_text=external_story.publisher,
    )
  }}
{% endfor %}
</div>
