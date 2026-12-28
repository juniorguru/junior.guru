---
title: Online akce pro začátečníky v programování
description: Online akce pro členy klubu junior.guru. Seznam akcí proběhlých i budoucích. Přednášky, streamy, Q&A, AMA, webináře, a další.
template: main_subnav.html
---

{% from 'macros.html' import lead, link_card, markdown, img, note with context %}

# Klubové akce

{% call lead() %}
Online přednášky a další akce pořádané junior.guru klubem.
Zveme si profíky na témata kolem programování nebo shánění první práce v oboru.
Pojetí akcí je vždy vyloženě pro začátečníky.
Žádná záplava odborných „termitů“, které ti nikdo nevysvětlil!
{% endcall %}

<div class="standout">
  <a
    class="btn brand-btn brand-btn-google"
    target="_blank"
    rel="noopener" href="https://calendar.google.com/calendar/u/0/r?cid=cc8h31glt4bj55c8arf8jvqivf5q6vkd%40import.calendar.google.com">
    {{ 'google'|icon }} Google Kalendář
  </a>
  <a
    class="btn brand-btn brand-btn-microsoft"
    target="_blank"
    rel="noopener" href="https://outlook.live.com/calendar/0/addcalendar?url=webcal%3A%2F%2Fjunior.guru%2Fapi%2Fevents.ics">
    {{ 'microsoft'|icon }} Outlook Kalendář
  </a>
  <a
    class="btn brand-btn brand-btn-apple"
    target="_blank"
    rel="noopener" href="webcal://junior.guru/api/events.ics">
    {{ 'apple'|icon }} Apple Kalendář
  </a>
  <a
    class="btn brand-btn brand-btn-youtube"
    target="_blank"
    rel="noopener" href="{{ brand.YOUTUBE_URL }}">
    {{ 'youtube'|icon }} YouTube
  </a>
  <a
    class="btn brand-btn brand-btn-email"
    href="{{ pages|docs_url('news.jinja')|url }}">
    {{ 'envelope-paper-fill'|icon }} Newsletter
  </a>
</div>

<div class="team">
<h2 class="visually-hidden">Tým</h2>
<div class="team-member">
  {{ img('static/avatars-participants/honza-javorek.jpg', 'Honza Javorek', 100, 100, lazy=False, class='team-member-photo') }}
  <div class="team-member-body">
    <h3 class="team-member-name">
      Honza Javorek
      <a class="team-member-link" href="{{ brand.FOUNDER_LINKEDIN_URL }}" target="_blank" rel="noopener">
        {{ 'linkedin'|icon }}
        <span class="visually-hidden">LinkedIn</span>
      </a>
    </h3>
    {% call markdown() -%}
      Autor projektu junior.guru. Shání hosty, stará se o propagaci, moderuje akce.
    {%- endcall %}
  </div>
</div>
<div class="team-member">
  {{ img('static/avatars-participants/tana-vachova.jpg', 'Táňa Váchová', 100, 100, lazy=False, class='team-member-photo') }}
  <div class="team-member-body">
    <h3 class="team-member-name">
      Táňa Váchová
      <a class="team-member-link" href="https://www.linkedin.com/in/t%C3%A1%C5%88a-v%C3%A1chov%C3%A1-512981330/" target="_blank" rel="noopener">
        {{ 'linkedin'|icon }}
        <span class="visually-hidden">LinkedIn</span>
      </a>
    </h3>
    {% call markdown() -%}
      Stará se o domlouvání termínů a veškerou administrativu kolem přípravy přednášek.
    {%- endcall %}
  </div>
</div>
{#
<div class="team-member">
  {{ img('static/avatars-participants/patrik-brnusak.jpg', 'Patrik Brnušák', 100, 100, lazy=False, class='team-member-photo') }}
  <div class="team-member-body">
    <h3 class="team-member-name">
      Patrik Brnušák
      <a class="team-member-link" href="https://www.linkedin.com/in/patrik-brnusak-cz/" target="_blank" rel="noopener">
        {{ 'linkedin'|icon }}
        <span class="visually-hidden">LinkedIn</span>
      </a>
    </h3>
    {% call markdown() -%}
      Technický mág, stará se o nahrávání záznamů.
    {%- endcall %}
  </div>
</div>
#}
</div>

{% call note(standout=True) %}
  {{ 'lightbulb'|icon }} Chceš juniorům taky něco ukázat nebo vysvětlit? Napiš na <a href="mailto:{{ brand.CONTACT_EMAIL }}">{{ brand.CONTACT_EMAIL }}</a> a třeba se domluvíme. Co to obnáší se dovíš v [návodu](speaker.md). Přednášející mají členství v klubu na rok zdarma.
{% endcall %}

{% if events_planned|length %}
## Plánované akce

<div class="link-cards wide">
  {% for event in events_planned %}
    {{ link_card(
      event.title,
      pages|docs_url(event.page_url)|url,
      caption=event.bio_name,
      thumbnail_url="static/" + event.plain_poster_path,
      badge_icon='bell-fill',
      badge_text='{:%-d.%-m.}'.format(event.start_at),
    ) }}
  {% endfor %}
</div>
{% endif %}

## Proběhlé akce

<div class="link-cards wide">
{% for event in events_archive %}
  {{ link_card(
    event.title,
    pages|docs_url(event.page_url)|url,
    caption=event.bio_name,
    thumbnail_url="static/" + event.plain_poster_path,
    badge_icon='unlock-fill' if event.public_recording_url else none,
    badge_text='Veřejný záznam' if event.public_recording_url else none,
  ) }}
{% endfor %}
</div>
