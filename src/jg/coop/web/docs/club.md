---
title: Klub pro začátečníky v programování
template: main_club.html
description: Přidej se na junior.guru Discord! Jsme tvoje online programovací parta, skupina, fórum. Začátečníci, kteří to myslí vážně. Profesionálové s chutí pomáhat. Svoje programování nebo hledání práce posuneš o 1 % každý den.
---

{% from 'macros.html' import blockquote_avatar, club_advice_section, club_events_section, club_interests_section, club_safety_section, img, lead, logos_list, markdown with context %}


<!-- pro koho je JG: pro všechny kdo něco dělají s kódem -->


<header class="masthead"><div class="masthead-container">
<div class="masthead-column">
<h1>Tvoje programovací parta</h1>
<div class="masthead-body">

{% call lead() %}
Začátečníci, kteří to myslí vážně. Profesionálové s chutí pomáhat. V klubu svoje dovednosti s kódem nebo hledání práce posuneš o **1 % každý den**.
{% endcall %}

<div class="numbers">
{% set years = today.year - 2021 %}
{% call markdown() %}
- **{{ members_total_count }}** členů klubu
- **{{ charts.members_women_today|round|int }}%** jsou ženy
- **{{ events_recordings_count }}** záznamů přednášek
- **{{ years }}** {{ years|nplurals("rok", "roky", "let") }} komunity
{% endcall %}
</div>

<div class="masthead-row">
<a class="masthead-button" href="#cenik">Přidej se</a>
<div class="masthead-members"><span class="members">
    {% for member in members|sample(8) %}
      {{ img('static/' + member.avatar_path, 'Profilovka člena klubu', 50, 50, lazy=False) }}
    {% endfor %}
</span></div>
</div>

</div></div>
<div class="masthead-column masthead-object-container">
  <lite-youtube class="video" videoid="d5Uu1jhaaBg" playlabel="Přehrát představení klubu" params="rel=0&modestbranding=1">
    <a href="https://www.youtube.com/watch?v=d5Uu1jhaaBg" target="_blank" rel="noopener noreferrer" class="lyt-playbtn" title="Přehrát představení klubu">
      <span class="lyt-visually-hidden">Přehrát představení klubu</span>
    </a>
  </lite-youtube>
</div>
</div></header>

<section class="section">
<h2>Získej parťáky, mentory, kamarády</h2>
{% call lead() %}
Začátečníci potřebují víc než [příručku](handbook/index.md). Nejvíc je posune, **když v tom všem nejsou sami**. Když jim někdo může pomoci se zapeklitou situací, dát zpětnou vazbu, dodat motivaci.

Jsme **online komunita** na [Discordu](https://discord.com/). Občas pořádáme přednášky, ale nejsme škola, neděláme kurzy. Sdílíme si tipy a postřehy. Podporujeme se a radíme, když někomu něco nejde, ať už jde o seniora nebo juniora. Dáváme si zpětnou vazbu. Dohazujeme si práci. Společně se radujeme z úspěchů. Můžeš se aktivně zapojit, nebo vše jen potichu sledovat.
{% endcall %}

<div class="standout"><div class="topics">
{% call markdown() %}
- {{ 'play-btn'|icon }} Každý měsíc přednáška
- {{ 'clock-history'|icon }} {{ events_recordings_count }} videozáznamů akcí
- {{ 'list-check'|icon }} Pracovní nabídky
- {{ 'compass'|icon }} Kariérní konzultace
- {{ 'person-check'|icon }} Zpětná vazba na CV
- {{ 'code-slash'|icon }} Zpětná vazba na kód
- {{ 'chat-dots'|icon }} Recenze a zkušenosti
- {{ 'heart'|icon }} Podpora a pochopení
- {{ 'person-plus'|icon }} Komunita, síť kontaktů
- {{ 'lightbulb'|icon }} Mentoring od profíků
- {{ 'patch-plus'|icon }} Slevy a soutěže
- {{ 'hand-thumbs-up'|icon }} Podporuješ junior.guru
{% endcall %}
</div></div>
<div class="blockquotes-roll animated">
{{ blockquote_avatar(
  'Jemně popostrkující a nějakou činnost vyvolávající a podněcující síla, kterou jsem potřebovala. Nacpat se sem byl moc dobrej napád.',
  'radka.jpg',
  'Radka S.',
  'Radka S.'
) }}
{{ blockquote_avatar(
  'Jako kluka z vesnice mě na programování vždy štvalo, že jsem na to byl hrozně moc sám. Jsem opravdu vděčný za tuto komunitu.',
  'lukas.jpg',
  'Lukáš',
  'Lukáš'
) }}
{{ blockquote_avatar(
  'Na webech, které jsem vytvořil, jsem nasekal tolik chyb. Nebýt junior.guru a skvělých lidí, kteří tam pomáhají, nepřišel bych na ně.',
  'sebastian.jpg',
  'Sebastian',
  'Sebastian'
) }}
{{ blockquote_avatar(
  'Môj obľúbený kanál na junior.guru je #práce-inzeráty, kde sú na jednom mieste všetky IT pozície vhodné pre juniorov a naviac aj ručne vložené od členov komunity. ‚Single Source of Truth‘, ktorý junior potrebuje, keď si hľadá prácu 👍',
  'barbora-l.jpg',
  'Barbora L.',
  'Barbora L.'
) }}
{{ blockquote_avatar(
  'Nakoukla jsem kvůli recenzím, ale našla jsem i mnoho jiného. Hodně mě to nakoplo k učení. Od kurzů prozatím upouštím, raději se učím vlastním tempem a v čase, který mi vyhovuje. Jsem tu jen pár dní a hodně jste mi pomohli se zorientovat.',
  'mouw.jpg',
  'Mouw',
  'Mouw'
) }}
{{ blockquote_avatar(
  'Hromada materiálů 👍 Zbloudilá duše se může zeptat na cestu, tipy a triky 👍 Může se pochlubit, postěžovat si, zafňukat 😅 Naprosto super!',
  'andrea-k.jpg',
  'Andrea K.',
  'Andrea K.'
) }}
</div>
</section>

{{ club_interests_section() }}

{{ club_events_section() }}


<section class="section">
<h2>Propoj se s lidmi z oboru</h2>
{% call lead() %}
O klub se stará **Honza Javorek, autor junior.guru**. Okolo se však „poflakuje“ i řada dalších **profíků s chutí pomáhat**. Partnerství klubu s **firmami a programátorskými komunitami** ti rozšíří možnosti zapojit se i jinde, propojit se s potenciálními zaměstnavateli a dovědět se o zajímavých akcích, případně na ně získat slevu.

{{ logos_list(sponsors, class="standout") }}
{{ logos_list(partners, class="standout") }}

Potkáš u nás samozřejmě i **stejné začátečníky, jako jsi ty**. Každý s jiným životním příběhem, ale s velmi podobnými dotazy a problémy. Mnozí si v klubu píšou **deníčky o cestě do IT**, které ti mohou sloužit jako zdroj inspirace a motivace.

<ul class="diaries standout-top">
{% for diary in club_diaries|sample(8) %}
  <li class="diaries-item" title="{{ diary.name }}" aria-label="{{ diary.name }}">{{ 'journal-bookmark-fill'|icon }} {{ diary.name|truncate(50, True, '…') }}</li>
{% endfor %}
</ul>
{% endcall %}
</section>


{{ club_safety_section() }}


{{ club_advice_section() }}


<div id="cenik" class="section-background yellow"><section class="section">

<h2>Přidej se k nám</h2>
{% call lead() %}
Zaregistruj se a nakoukni, jak to u nás vypadá. Kartu nezadáváš. Klidně si všechno nejdřív vyzkoušej. Pokud ti klub nesedne, prostě akorát po dvou týdnech nedoplníš platební údaje a systém tě automaticky odebere.
{% endcall %}

<div class="pricing standout">
  <div class="pricing-block pulse-hover">
    <h3 class="pricing-heading">Zdarma na 14 dní</h3>
    <p class="pricing-subheading">Potom <strong>299 Kč</strong> měsíčně<sup>*</sup></p>
    <ul class="pricing-benefits">
      {# <li class="pricing-benefits-item price"><strong>Zdarma na 14 dní</strong></li> #}
      <li class="pricing-benefits-item">{{ 'check-circle-fill'|icon }} Bez zadávání karty, bez placení</li>
      <li class="pricing-benefits-item">{{ 'check-circle-fill'|icon }} Po 2 týdnech se rozhodneš</li>
      <li class="pricing-benefits-item">{{ 'check-circle-fill'|icon }} I potom to jde kdykoliv zrušit</li>
    </ul>
    <a class="pricing-button" href="https://juniorguru.memberful.com/checkout?plan=143775">Bezplatně vyzkoušet</a>
  </div>
</div>

{% call markdown() %}
[Obchodní podmínky](tos.md) jsou napsané lidsky, klidně si je projdi. Je to smlouva, kterou mezi sebou budeme mít. Odkazuje se na [pravidla chování](coc.md), tak na ně taky mrkni, ať znáš mantinely a víš kam pro pomoc. [Zásady ochrany osobních údajů](privacy.md) popisují, jaká data o tobě Honza má a jak s nimi zachází.
{% endcall %}

<p class="pricing-note">
  <small>
    <sup>*</sup> Žádný háček, ani skrytá podmínka. Tohle je jen poznámka na okraj, že pokud by se ti v klubu líbilo, ale 299 Kč měsíčně je na tebe moc, můžeš <a href="{{ pages|docs_url('finaid.md')|url }}">požádat o roční stipendium</a>.
  </small>
</p>
</section></div>


<section class="section">
<h2>Otázky?</h2>
{% call lead() %}
Vrtá ti hlavou, jak přesně to celé funguje? Máš nějaké problémy s registrací nebo s Discordem? Zajímají tě veškeré detaily ohledně placení? Vypršela ti platnost karty? Prolétni si **otázky a odpovědi**.
{% endcall %}

<div class="standout"><div class="topics topics-grid">
{% call markdown() %}
- [{{ 'person-plus'|icon }} Členství v klubu](faq.md#jak-funguje-clenstvi)
- [{{ 'person-check'|icon }} Pro koho je klub](faq.md#je-to-jen-pro-zacatecniky)
- [{{ 'compass'|icon }} Co je a není klub](faq.md#jak-se-klub-lisi-od-skol-akademii-a-kurzu)
- [{{ 'chat-right'|icon }} Discord](faq.md#proc-zrovna-discord)
- [{{ 'credit-card'|icon }} Placení za klub](faq.md#proc-je-klub-placeny)
- [{{ 'three-dots'|icon }} Další](faq.md)
{% endcall %}
</div></div>
</section>

