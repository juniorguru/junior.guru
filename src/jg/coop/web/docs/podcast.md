---
title: Podcast o programování a kariéře v IT
description: Jak začít s programováním? Jak najít práci v IT? Přinášíme odpovědi, inspiraci, motivaci.
template: main_podcast.html
---

{% from 'macros.html' import lead, markdown, img, link_card with context %}

# Podcast

<script type="application/ld+json">{{ podcast_series_json_ld()|json_ld }}</script>

{% call lead() %}
Podcast pro juniory v IT! Jak začít s programováním? Jak najít práci v IT? Přinášíme odpovědi, inspiraci, motivaci.
{% endcall %}

<div class="standout">
  <a class="btn brand-btn brand-btn-youtube" target="_blank" rel="noopener" href="{{ brand.YOUTUBE_URL }}">{{ 'youtube'|icon }} YouTube</a>
  <a class="btn brand-btn brand-btn-spotify" target="_blank" rel="noopener" href="{{ brand.PODCAST_SPOTIFY_URL }}">{{ 'spotify'|icon }} Spotify</a>
  <a class="btn brand-btn brand-btn-apple-podcasts" target="_blank" rel="noopener" href="{{ brand.PODCAST_APPLE_URL }}">{{ 'apple'|icon }} Apple</a>
  <a class="btn brand-btn brand-btn-rss" target="_blank" rel="noopener" href="{{ brand.PODCAST_FEED_URL }}">{{ 'rss-fill'|icon }} RSS</a>
  <a class="btn brand-btn brand-btn-email" href="{{ pages|docs_url('news.jinja')|url }}">{{ 'envelope-paper-fill'|icon }} Newsletter</a>
</div>

<div class="team">
<h2 class="visually-hidden">Tým</h2>
<div class="team-member">
  {{ img('static/avatars-participants/pavlina-fronkova.jpg', 'Pája Froňková', 100, 100, lazy=False, class='team-member-photo') }}
  <div class="team-member-body">
    <h3 class="team-member-name">
      Pája Froňková
      <a class="team-member-link" href="https://www.linkedin.com/in/pavlinafronkova/" target="_blank" rel="noopener">
        {{ 'linkedin'|icon }}
        <span class="visually-hidden">LinkedIn</span>
      </a>
    </h3>
    {% call markdown() -%}
      Autorka podcastu, datová analytička, PyLady. Vymýšlí témata, zve hosty, moderuje. Natáčí a stříhá epizody.
    {%- endcall %}
  </div>
</div>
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
      Autor projektu junior.guru. Pomáhá shánět hosty, stará se o technické zázemí a propagaci podcastu.
    {%- endcall %}
  </div>
</div>
</div>

## Epizody

Poučky praví, že podcast se stává kvalitním a slavným, až když se autoři zajedou a vymluví, což trvá přibližně 100 epizod. Chceme vydávat zhruba **jednu epizodu měsíčně**, takže špičkové kvality a věčné slávy plánujeme dosáhnout kolem roku 2030. Znělku nám na míru složil [Patrik Veltruský](https://veltrusky.net/), děkujeme!

<div class="link-cards link-cards-compact">
{% for podcast_episode in podcast_episodes %}
  {{
    link_card(
      podcast_episode.format_title(number=False, affiliation=False),
      pages|docs_url(podcast_episode.page_url)|url,
      caption='{:%-d.%-m.%Y}'.format(podcast_episode.publish_on),
      thumbnail_url='static/' + podcast_episode.image_path,
      badge_icon="hash",
      badge_text=podcast_episode.number|string,
    )
  }}
{% endfor %}
</div>
