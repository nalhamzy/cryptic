"""The "get the app" bar at the very top of every page.

Used by build_learn.py and build_daily.py; the hand-written pages (index,
privacy, support) carry the same markup, pasted from bar("") between the
app-top-bar comments. Rules: ops/monitoring/web-sites/APP_BANNER_RULES.md in
the studio repo.

Both store pages answered 200 with the app name on 2026-12-13. If one goes
down, drop its link here and in the hand-written pages.
"""

IOS = "https://apps.apple.com/app/apple-store/id6832075752?pt=118712129&amp;ct=top-bar&amp;mt=8"
PLAY = ("https://play.google.com/store/apps/details?id=com.idealai.cryptic"
        "&amp;utm_source=cryptic-site&amp;utm_campaign=top-bar")

_BAR = """<!-- app-top-bar -->
<style>
.appbar{background:#942A3C;color:#fff;font:600 14px/1.3 -apple-system,"Segoe UI",Roboto,sans-serif}
.appbar-in{max-width:760px;margin:0 auto;padding:7px 12px;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:6px 10px}
.appbar-in img{width:22px;height:22px;border-radius:6px;display:block}
.appbar-s{display:flex;gap:8px}
.appbar-s a{background:#fff;color:#942A3C;padding:4px 10px;border-radius:8px;font-weight:700;text-decoration:none;white-space:nowrap}
@media (max-width:359px){.appbar-in img{display:none}}
</style>
<div class="appbar"><div class="appbar-in"><img src="{up}icon.png" alt="" width="22" height="22"><span>Get the free app</span><span class="appbar-s"><a href="IOS_URL" data-gs="ios">App Store</a><a href="PLAY_URL" data-gs="android">Google Play</a></span></div></div>
<script>document.querySelectorAll('.appbar a[data-gs]').forEach(function(a){a.addEventListener('click',function(){if(typeof gtag==='function')gtag('event','store_click',{store:a.getAttribute('data-gs'),placement:'top_bar'});});});</script>
<!-- /app-top-bar -->"""


def bar(up):
    """The bar's markup for a page `up` levels below the site root ("", "../")."""
    return _BAR.replace("IOS_URL", IOS).replace("PLAY_URL", PLAY).replace("{up}", up)


if __name__ == "__main__":
    # Put the bar into (or refresh it in) the hand-written pages.
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    for name in ["index.html", "privacy.html", "support.html"]:
        p = root / name
        s = p.read_text(encoding="utf-8")
        if "<!-- app-top-bar -->" in s:
            s = re.sub(r"<!-- app-top-bar -->.*?<!-- /app-top-bar -->", lambda m: bar(""), s, flags=re.S)
        else:
            assert s.count("<body>") == 1, name
            s = s.replace("<body>", "<body>\n" + bar(""), 1)
        p.write_text(s, encoding="utf-8")
        print("bar in", name)
