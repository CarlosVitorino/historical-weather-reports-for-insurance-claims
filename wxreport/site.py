"""The look every market's pages share: the page shell (layout), the CSS, the region menu and the analytics beacons.

Each market's own pages (home, order form, indexes) are in markets/<code>/site.py.

Audience: adjusters, public adjusters, roofing contractors, attorneys and policyholders documenting a loss.
Principles: say each thing once, in plain words; show the product with real data (the hero map and the wind
chart are drawn from the sample report by scripts/make_site_map.py); put the order form where people land.
"""
import json
import re
from html import escape

from . import BRAND
from .brand import FAVICON, mark_svg
from .assets import asset  # noqa: F401  (re-exported: pages import asset from here)

# Self-hosted (SIL OFL, see /static/fonts/OFL.txt): no third-party requests from buyers' browsers.
FONT_FACES = """
@font-face{font-family:Geist;src:url(/static/fonts/Geist-Variable.woff2) format("woff2");font-weight:100 900;
  font-style:normal;font-display:swap}
@font-face{font-family:"Geist Mono";src:url(/static/fonts/GeistMono-Variable.woff2) format("woff2");font-weight:100 900;
  font-style:normal;font-display:swap}
"""
FONTS = '<link rel="preload" href="/static/fonts/Geist-Variable.woff2" as="font" type="font/woff2" crossorigin>'
MAP_ASSETS = ('<link rel="preconnect" href="https://tile.openstreetmap.org" crossorigin>'   # map tiles start sooner
              '<link rel="stylesheet" href="/static/vendor/leaflet/leaflet.css">'
              '<script defer src="/static/vendor/leaflet/leaflet.js"></script>'
              f'<script defer src="{asset("order.js")}"></script><script defer src="{asset("hero.js")}"></script>'
              f'<script defer src="{asset("storms.js")}"></script>')

CSS = FONT_FACES + """
:root{
  --navy-950:#07111f;--navy-900:#0b1a2e;--navy-800:#12263f;--navy-700:#1c3554;--navy-100:#e8eef5;
  --ink:#14202e;--body:#3a4757;--muted:#5d6b7c;--faint:#8a96a5;--rule:#e1e6ec;--paper:#fbfaf7;--white:#fff;
  --amber:#f2a93b;--amber-ink:#8a5a0b;--amber-50:#fdf5e8;--green:#1f7a4d;--green-50:#e9f5ef;--red:#a33a2b;
  --sky:#3d7fc2;
  --sans:Geist,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
  --mono:"Geist Mono",ui-monospace,"SF Mono",Menlo,Consolas,monospace;
  --shadow:0 1px 2px rgba(7,17,31,.05),0 10px 30px rgba(7,17,31,.07);
  /* Layout standard (docs/design-guide.md). Every page lines up with the header: one gutter, three widths. */
  --w-page:1160px;      /* header, footer and every wide page: home, reports, storm reports, warnings, free check */
  --w-text:720px;       /* reading pages: guides, methodology, legal (about 70 characters a line) */
  --w-form:680px;       /* one-task pages: order, confirm, order status */
  --gutter:24px;        /* side padding of every container; 16px on phones */
  --page-top:48px;--page-bottom:96px;   /* space above and below the content of a .page */
  --fs-title:clamp(1.9rem,4vw,2.5rem);  /* the h1 of every page that has no dark hero */
  --measure:42rem;      /* longest line for a lede or any paragraph in a wide page */
  /* corner radii: small controls, inputs and buttons, cards and panels, pills */
  --r-xs:6px;--r-sm:8px;--r-md:12px;--r-lg:16px;--r-pill:999px;--radius:var(--r-md);
}
@media (max-width:640px){:root{--gutter:16px;--page-top:32px;--page-bottom:64px}}
*{box-sizing:border-box}
.consent{display:flex;gap:10px;align-items:flex-start;font-size:14px;line-height:1.45;font-weight:400;margin:16px 0 4px}
.consent input{margin-top:3px;flex:none;width:auto}
@media (max-width:640px){.consent input{width:22px;height:22px;margin-top:0}}
.dep-links a{display:inline-block;margin:0 12px 6px 0}
[hidden]{display:none!important}
html{scroll-behavior:smooth}
body{margin:0;font:16px/1.6 var(--sans);color:var(--body);background:var(--paper);-webkit-font-smoothing:antialiased}
a{color:var(--navy-700)}
img{max-width:100%;display:block}
.wrap{max-width:var(--w-page);margin:0 auto;padding:0 var(--gutter)}
/* .page: the one container for a page's content when it has no full-width hero. Add .page-text or
   .page-form for the narrower widths; .page-tool for full-screen tools that need less space on top. */
.page{max-width:var(--w-page);margin:0 auto;padding:var(--page-top) var(--gutter) var(--page-bottom)}
.page-text{max-width:var(--w-text)}
.page-form{max-width:var(--w-form)}
.page-tool{padding-top:calc(var(--page-top) / 2)}
.page-title,.page h1{font-size:var(--fs-title);line-height:1.12;letter-spacing:-.035em}
@media (max-width:640px){.page-tool h1{font-size:1.6rem}}   /* tools keep the map or list in view on phones */
h1,h2,h3{color:var(--ink);font-family:var(--sans);font-weight:600;margin:0}
h1,h2{text-wrap:balance}
h1{font-size:clamp(2.3rem,4.8vw,3.6rem);line-height:1.03;letter-spacing:-.045em}
h2{font-size:clamp(1.75rem,3.2vw,2.5rem);line-height:1.1;letter-spacing:-.035em}
h3{font-size:1.1rem;font-weight:600;letter-spacing:-.015em;line-height:1.3}
.eyebrow{font:500 .74rem/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--amber-ink);margin:0}
.lede{font-size:1.1rem;line-height:1.6;color:var(--muted);max-width:var(--measure);text-wrap:pretty;margin:0}
.num{font-variant-numeric:tabular-nums}

/* header */
.top{position:sticky;top:0;z-index:1200;background:rgba(11,26,46,.94);backdrop-filter:saturate(1.4) blur(10px);
  border-bottom:1px solid rgba(255,255,255,.06)}
.top .wrap{display:flex;align-items:center;justify-content:space-between;height:62px;gap:16px}
.brand{display:flex;align-items:center;gap:10px;color:#fff;text-decoration:none;font-weight:650;font-size:1.08rem;
  letter-spacing:-.025em;white-space:nowrap}
.brand svg{flex:none;border-radius:var(--r-xs)}
.top nav{display:flex;align-items:center;gap:24px}
.top nav a{color:#c3cfdc;text-decoration:none;font-size:.93rem}
.top nav a:hover{color:#fff}
.top nav a.btn-amber,.top nav a.btn-amber:hover{color:#1b1205}
@media (max-width:960px){.top nav a.hide-sm,.ndrop{display:none}}
.ndrop{position:relative}
.ndrop summary{list-style:none;cursor:pointer;color:#c3cfdc;font-size:.93rem;display:inline-flex;align-items:center;gap:6px}
.ndrop summary::-webkit-details-marker{display:none}
.ndrop summary:hover,.ndrop[open] summary{color:#fff}
.ndrop[open] summary svg:last-child{transform:rotate(180deg)}
.nregion summary{box-sizing:border-box;height:34px;padding:0 10px;border:1px solid rgba(195,207,220,.28);border-radius:var(--r-sm);font:500 .8rem/1 var(--mono);letter-spacing:.04em}
.nregion summary:hover,.nregion[open] summary{border-color:rgba(195,207,220,.6)}
.nregion .ndrop-panel{left:auto;right:0;min-width:300px;padding:10px}
.rg-h{margin:2px 8px 6px;font:500 .68rem/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--faint)}
.rg-row{display:grid;grid-template-columns:34px 1fr;align-items:center;gap:0 12px;padding:8px 10px;border-radius:var(--r-md);min-width:260px}
.rg-row.here{background:var(--paper);box-shadow:inset 0 0 0 1px var(--rule)}
.top nav .ndrop-panel a.rg-main,.top nav a.rg-main,.rg-main{grid-column:1/-1;display:grid;grid-template-columns:34px 1fr auto;align-items:center;gap:12px;padding:0;color:var(--ink);text-decoration:none;background:none}
.top nav .ndrop-panel a.rg-main:hover b{text-decoration:underline;text-underline-offset:3px}
.top nav .ndrop-panel a.rg-main:hover{background:none}
.rg-main b{font-weight:600}
.rg-code{display:grid;place-items:center;width:34px;height:24px;border-radius:var(--r-xs);background:var(--navy-800);color:#fff;font:600 .7rem/1 var(--mono);letter-spacing:.06em}
.rg-check{color:var(--green);font-weight:700;font-size:.9rem}
.rg-lang{grid-column:2;justify-self:start;display:inline-flex;margin-top:6px;padding:2px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-xs)}
.top nav .ndrop-panel .rg-lang a,.top nav .rg-lang a{padding:3px 10px;border-radius:var(--r-xs);font-size:.76rem;line-height:1.4;color:var(--muted);text-decoration:none}
.top nav .ndrop-panel .rg-lang a:hover,.top nav .rg-lang a:hover{color:var(--ink);background:var(--navy-100)}
.top nav .ndrop-panel .rg-lang a.on,.top nav .rg-lang a.on{background:var(--navy-800);color:#fff}
/* phone menu: region and language first, in the menu's own dark style, one line per region */
.rg-menu{margin:4px 0 8px;padding:0 0 10px;border-bottom:1px solid rgba(255,255,255,.1)}
.rg-menu .rg-h{margin:0 0 8px;color:#8a9bb0}
.rg-menu .rg-row{min-width:0;display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 10px;margin-bottom:6px;
  border-radius:var(--r-md);border:1px solid rgba(255,255,255,.1);background:transparent;box-shadow:none}
.rg-menu .rg-row.here{background:rgba(255,255,255,.06);border-color:rgba(242,169,59,.55)}
.top nav .mnav-panel .rg-menu a.rg-main{display:flex;align-items:center;gap:10px;border-bottom:0;padding:4px 0;font-size:.95rem;color:#e4ebf3}
.rg-menu .rg-code{background:rgba(255,255,255,.12)}
.rg-menu .rg-check{display:none}
.rg-menu .rg-lang{margin:0;flex:none;background:transparent;border-color:rgba(255,255,255,.18)}
.top nav .mnav-panel .rg-menu .rg-lang a{border-bottom:0;padding:6px 11px;font-size:.8rem;color:#c3cfdc}
.top nav .mnav-panel .rg-menu .rg-lang a.on{background:#f2a93b;color:#0b1a2e}
.ndrop-panel{position:absolute;top:calc(100% + 14px);left:-14px;min-width:290px;padding:8px;background:#fff;
  border:1px solid var(--rule);border-radius:var(--r-md);box-shadow:var(--shadow);display:grid}
.top nav .ndrop-panel a{color:var(--ink);padding:9px 12px;border-radius:var(--r-sm)}
.top nav .ndrop-panel a:hover{background:var(--navy-100);color:var(--ink)}
.top nav .ndrop-panel a.ndrop-all{border-top:1px solid var(--rule);border-radius:0 0 var(--r-sm) var(--r-sm);margin-top:4px;color:var(--muted)}
.top nav .ndrop-panel a small{display:block;color:var(--muted);font-size:.8rem;line-height:1.3;margin-top:1px}
.top nav .ndrop-panel a b{font-weight:550}
.mnav-h{margin:12px 0 4px;font:500 .7rem/1.3 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:#8a9bb0}
.mnav-h:first-child{margin-top:0}
/* report cards: one toned photo each, then a real figure from that report's sample */
.rt-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px}
.rt-three{grid-template-columns:repeat(3,minmax(0,1fr))}
@media (max-width:960px){.rt-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:640px){.rt-grid,.rt-three{grid-template-columns:1fr}}
@media (max-width:640px){.rt-compact{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.rt-compact .rt-when,.rt-compact .rt-text{display:none}
  .rt-compact .rt-body{padding:10px 12px;gap:0;font-size:.85rem}.rt-compact .rt-ph b{left:10px;right:10px;bottom:8px;font-size:.92rem}}
.rt-card{display:flex;flex-direction:column;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);overflow:hidden;
  text-decoration:none;color:var(--body);box-shadow:0 1px 2px rgba(7,17,31,.04);transition:transform .15s,box-shadow .15s,border-color .15s}
.rt-card:hover{transform:translateY(-3px);border-color:#c6d0db;box-shadow:0 2px 4px rgba(7,17,31,.06),0 18px 40px rgba(7,17,31,.13)}
.rt-card:focus-visible{outline:3px solid var(--amber);outline-offset:2px}
.rt-ph{position:relative;display:block;aspect-ratio:8/5;background:var(--navy-800);overflow:hidden}
.rt-ph img{width:100%;height:100%;object-fit:cover;transition:transform .35s}
.rt-card:hover .rt-ph img{transform:scale(1.04)}
.rt-ph:after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(7,17,31,0) 42%,rgba(7,17,31,.82) 100%)}
.rt-ph b{position:absolute;z-index:1;left:16px;right:16px;bottom:12px;color:#fff;font-size:1.12rem;font-weight:600;letter-spacing:-.02em}
.rt-body{flex:1;display:flex;flex-direction:column;gap:12px;padding:16px;font-size:.93rem;line-height:1.5}
.rt-text{color:var(--ink);font-weight:550;min-height:3em}
.rt-when{flex:1}
.rt-when{list-style:none;margin:0;padding:12px 0 0;display:grid;gap:7px;align-content:start;border-top:1px solid var(--rule);color:var(--ink);font-size:.87rem;line-height:1.35}
.rt-when li{position:relative;padding-left:14px}
.rt-when li:before{content:"";position:absolute;left:0;top:.48em;width:6px;height:6px;border-radius:50%;background:var(--amber)}
.rt-link{color:var(--navy-700);font-weight:550;font-size:.9rem}
.rt-link i{font-style:normal;display:inline-block;transition:transform .15s}.rt-card:hover .rt-link i{transform:translateX(3px)}
.rt-credit{margin:16px 0 0;font-size:.74rem;line-height:1.5;color:var(--faint)}.rt-credit a{color:inherit}
.rt-more{margin:22px 0 0}
/* a report's own page */
.rh{min-height:0}
.rh-main{display:grid;width:100%;grid-template-columns:minmax(0,1fr) minmax(360px,500px);gap:clamp(32px,5vw,72px);align-items:center;padding-top:clamp(36px,6vh,64px);padding-bottom:clamp(44px,7vh,76px)}
.rh h1{font-size:clamp(2.2rem,4.4vw,3.4rem)}
.rh .crumbs,.rh .crumbs a{color:#8fa3b8}
.rh-up{margin:14px 0 0;font-size:.78rem;color:#7f93a8}
.rp-chart{margin:0;padding:14px 16px 12px;border-top:0}.rp-chart svg{display:block;width:100%;height:auto}
.rp-chart .vis-cap{margin-top:6px}
.rp-note{margin:0;padding:10px 16px 0;font:500 .7rem/1.3 var(--mono);letter-spacing:.04em;text-transform:uppercase;color:var(--faint)}
.rs{padding:80px 0}
.rs-two{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:clamp(32px,6vw,80px);align-items:center}
.rs h2{margin:12px 0 0}
.rc-list{list-style:none;margin:26px 0 0;padding:0;display:grid;gap:12px}
.rc-list li{position:relative;padding-left:30px;color:var(--ink)}
.rc-list li:before{content:"";position:absolute;left:0;top:.14em;width:20px;height:20px;border-radius:50%;background:var(--green-50) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 18'%3E%3Cpath d='M5 9.3l2.6 2.6 5.4-5.6' fill='none' stroke='%231f7a4d' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/20px}
.rs-more{margin:22px 0 0;color:var(--muted);font-size:.93rem}
.rs-pages{position:relative;display:block;aspect-ratio:1/1.08}
.rs-pages a{position:absolute;display:block;width:68%;background:#fff;border:1px solid var(--rule);border-radius:var(--r-xs);overflow:hidden;
  box-shadow:0 2px 4px rgba(7,17,31,.08),0 20px 46px rgba(7,17,31,.16);transition:transform .15s}
.rs-pages img{width:100%;height:auto}
.rs-pages a:first-child{right:0;top:0;transform:rotate(2deg)}
.rs-pages a:last-child{left:0;bottom:0;transform:rotate(-2deg)}
.rs-pages a:hover{transform:rotate(0) translateY(-3px);z-index:2}
.rs-who{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}
.rs-who li{padding:20px;background:var(--paper);border:1px solid var(--rule);border-top:3px solid var(--navy-700);border-radius:var(--r-md)}
.rs-who p{margin:6px 0 0;color:var(--muted);font-size:.93rem;line-height:1.55}
.rs-lim{display:grid;grid-template-columns:minmax(0,.85fr) minmax(0,1.15fr);gap:clamp(28px,5vw,64px);align-items:start}
.rs-limits{list-style:none;margin:0;padding:6px 22px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.rs-limits li{position:relative;padding:15px 0 15px 26px;color:var(--ink);line-height:1.55;border-bottom:1px solid var(--rule)}
.rs-limits li:last-child{border-bottom:0}
.rs-limits li:before{content:"";position:absolute;left:2px;top:1.45em;width:12px;height:2px;background:var(--amber)}
.rs-guides{margin-top:40px;padding-top:28px;border-top:1px solid var(--rule)}
.rs-guides .glist{margin-top:14px;grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}
.rs-guides .glist a{height:100%;background:var(--paper)}
@media (max-width:960px){.rh-main{grid-template-columns:1fr}.rs-two,.rs-lim{grid-template-columns:1fr}.rs{padding:60px 0}
  .rs-pages{max-width:460px;margin:0 auto;width:100%}}
/* /reports */
.rx{padding:clamp(44px,8vh,80px) 0;color:#c9d5e3;background:radial-gradient(1000px 500px at 80% 0,#1f3d63 0%,rgba(31,61,99,0) 65%),var(--navy-900)}
.rx .crumbs,.rx .crumbs a{color:#8fa3b8}.rx .eyebrow{color:var(--amber)}
.rx h1{color:#fff;margin:14px 0 14px}.rx .lede{color:#aebdcd}
.rx-main{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:clamp(24px,5vw,64px);align-items:center;padding:30px;
  background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.rx-main h2{margin:8px 0 10px;font-size:clamp(1.5rem,2.6vw,2rem)}
.rx-main .lede{font-size:1rem}.rx-main .cta-row{margin-top:20px}
.rx-main img{width:100%;height:330px;object-fit:cover;object-position:top;border:1px solid var(--rule);border-radius:var(--r-sm);box-shadow:var(--shadow)}
@media (max-width:960px){.rx-main{grid-template-columns:1fr;padding:22px}}
.rs-tbl{width:100%;border-collapse:separate;border-spacing:0;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);overflow:hidden;font-size:.93rem}
.rs-tbl th,.rs-tbl td{padding:13px 16px;text-align:left;border-bottom:1px solid var(--rule);vertical-align:top}
.rs-tbl thead th{font:500 .68rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);background:var(--paper)}
.rs-tbl tr:last-child td,.rs-tbl tr:last-child th{border-bottom:0}.rs-tbl tbody th{font-weight:600;color:var(--ink)}
.rs-tbl tbody th a{color:inherit}
@media (max-width:640px){.rs-tbl thead{display:none}.rs-tbl,.rs-tbl tbody,.rs-tbl tr,.rs-tbl td,.rs-tbl th{display:block}
  .rs-tbl tr{padding:12px 16px;border-bottom:1px solid var(--rule)}.rs-tbl td,.rs-tbl th{padding:2px 0;border:0}
  .rs-tbl tr:last-child{border-bottom:0}}
.article h3{font-size:1rem;margin:20px 0 6px}
.sr-car{display:block;margin-top:10px;font-size:.88rem}
.fld-time{max-width:48%}
@media (max-width:640px){.fld-time{max-width:none}}
.mnav{display:none}
@media (max-width:960px){
  .top nav{gap:12px}
  .mnav{display:block}
  .mnav summary{list-style:none;cursor:pointer;width:40px;height:40px;display:grid;place-content:center;gap:5px;border-radius:var(--r-sm);
    border:1px solid rgba(255,255,255,.18)}
  .mnav summary::-webkit-details-marker{display:none}
  .mnav summary span{display:block;width:18px;height:2px;border-radius:1px;background:#e4ebf3;transition:transform .15s,opacity .15s}
  .mnav[open] summary span:nth-child(1){transform:translateY(7px) rotate(45deg)}
  .mnav[open] summary span:nth-child(2){opacity:0}
  .mnav[open] summary span:nth-child(3){transform:translateY(-7px) rotate(-45deg)}
  .mnav-panel{position:fixed;top:62px;left:0;right:0;display:flex;flex-direction:column;padding:8px 16px 18px;
    background:var(--navy-900);border-bottom:1px solid rgba(255,255,255,.08);box-shadow:0 18px 40px rgba(7,17,31,.35);
    max-height:calc(100vh - 62px);max-height:calc(100dvh - 62px);overflow:auto;overscroll-behavior:contain;
    padding-bottom:calc(18px + env(safe-area-inset-bottom))}   /* dvh: iPhone Safari's toolbar hid the end of the menu */
  .top nav .mnav-panel a{color:#e4ebf3;font-size:1rem;padding:13px 4px;border-bottom:1px solid rgba(255,255,255,.07)}
  .top nav .mnav-panel a:hover{color:#fff}
  .top nav .mnav-panel a:last-child{border-bottom:0}
}
@media (max-width:640px){.top .btn{padding:0 11px;font-size:.84rem}.top .nav-price{display:none}}
.top nav>.btn{white-space:nowrap}
@media (max-width:640px){.top .brand{font-size:.95rem}.top .wrap{padding:0 16px}}

/* buttons */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;font:560 1rem/1 var(--sans);
  letter-spacing:-.01em;padding:14px 22px;border-radius:var(--r-sm);border:0;cursor:pointer;text-decoration:none;
  transition:background .15s,transform .08s}
.btn:active{transform:translateY(1px)}
.btn-amber{background:var(--amber);color:#1b1205}.btn-amber:hover{background:#f6b856}
.btn-navy{background:var(--navy-800);color:#fff}.btn-navy:hover{background:var(--navy-700)}
.btn-ghost{background:#fff;color:var(--navy-800);border:1px solid #c6d0db}.btn-ghost:hover{border-color:var(--navy-700)}
.top .btn{display:inline-flex;align-items:center;height:34px;padding:0 14px;border-radius:var(--r-sm);font-size:.88rem;line-height:1}   /* the height of the region menu */
.btn-block{width:100%}
.btn[aria-busy=true]{opacity:.7;cursor:progress}
.linkbtn{background:none;border:0;padding:0;font:500 .88rem var(--sans);color:var(--sky);cursor:pointer;
  display:inline-flex;align-items:center;gap:6px}
.linkbtn:hover{text-decoration:underline}

/* sections */
section{padding:104px 0}
section.alt{background:#fff;border-top:1px solid var(--rule);border-bottom:1px solid var(--rule)}
.section-head{max-width:44rem;margin:0 0 48px;display:grid;gap:12px}
.section-head.center{margin-left:auto;margin-right:auto;text-align:center;justify-items:center}
@media (max-width:640px){section{padding:72px 0}.section-head{margin-bottom:32px}}

/* hero: one message, one action, one product visual; always fits the window on desktop */
.hero{--pad:clamp(20px,4.5vh,56px);--strip:52px;display:flex;flex-direction:column;
  min-height:calc(100svh - 62px);color:#c9d5e3;padding:0;
  background:radial-gradient(1000px 600px at 80% 10%,#1f3d63 0%,rgba(31,61,99,0) 65%),var(--navy-900)}
.hero-main{flex:1;display:grid;grid-template-columns:minmax(0,1fr) minmax(360px,460px);gap:clamp(32px,5vw,72px);
  align-items:center;padding-top:var(--pad);padding-bottom:var(--pad)}
.hero .eyebrow{color:var(--amber)}
.hero h1{color:#fff;margin:16px 0 18px;font-size:clamp(2.3rem,min(5.2vw,8vh),4.1rem)}
.hero .lede{color:#aebdcd;max-width:32rem;font-size:clamp(1rem,1.1vw + .4rem,1.15rem)}
.cta-row{display:flex;flex-wrap:wrap;gap:12px;margin-top:clamp(20px,4vh,32px)}
.cta-row .btn{padding:15px 24px;font-size:1rem}
.btn-ghost-dark{background:transparent;color:#e4ebf3;border:1px solid rgba(255,255,255,.25)}
.btn-ghost-dark:hover{background:rgba(255,255,255,.06)}
.assure{display:flex;flex-wrap:wrap;gap:8px 20px;margin:18px 0 0;padding:0;list-style:none;font-size:.86rem;color:#8fa3b8}
.assure li{display:flex;align-items:center;gap:7px}
.assure li:before{content:"";width:6px;height:6px;border-radius:50%;background:var(--amber)}
.hero-strip{flex:none;height:var(--strip);border-top:1px solid rgba(255,255,255,.07);background:rgba(7,17,31,.55)}
.hero-strip .wrap{height:100%;display:flex;flex-wrap:wrap;gap:6px 26px;align-items:center;justify-content:center;
  font-size:.84rem;color:#7f93a8}
.hero-strip b{color:#cfd9e4;font-weight:500}

/* the report card (page 1 of the sample report), sized to the space the hero leaves */
.rp.rp-auto{height:auto}
.rp{background:#fff;color:var(--body);border-radius:var(--r-lg);overflow:hidden;display:flex;flex-direction:column;
  height:clamp(430px,calc(100svh - 62px - var(--strip) - 2 * var(--pad)),700px);
  box-shadow:0 30px 70px -20px rgba(0,0,0,.5),0 10px 24px rgba(0,0,0,.18)}
.rp-head{flex:none;display:flex;gap:10px;align-items:center;padding:12px 16px;border-bottom:1px solid var(--rule)}
.rp-head svg{flex:none;border-radius:var(--r-xs)}
.rp-head .k{font:500 .64rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.rp-head b{display:block;color:var(--ink);font-size:.9rem;font-weight:600;letter-spacing:-.015em}
.rp-head span{color:var(--muted);font-size:.8rem}
#hero-map{flex:1;min-height:120px;background:#eef1f4}
#hero-map .leaflet-tile-pane{filter:grayscale(1) contrast(.92) brightness(1.06)}
#hero-map .leaflet-tooltip{font:600 .72rem/1.25 var(--sans);color:var(--ink);border-radius:var(--r-xs);padding:3px 6px;
  border:1px solid var(--rule);box-shadow:0 2px 8px rgba(0,0,0,.12)}
.mc-legend{flex:none;display:flex;flex-wrap:wrap;gap:4px 12px;margin:0;padding:8px 16px;list-style:none;font-size:.72rem;
  color:var(--muted);border-top:1px solid var(--rule)}
.mc-legend li{display:flex;align-items:center;gap:5px}
.facts{flex:none;display:grid;grid-template-columns:1fr 1fr;margin:0;border-top:1px solid var(--rule)}
.facts div{padding:10px 16px;border-bottom:1px solid var(--rule)}
.facts div:nth-child(odd){border-right:1px solid var(--rule)}
.facts dt{font:500 .62rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.facts dd{margin:2px 0 0;color:var(--muted);font-size:.76rem;line-height:1.35}
.facts dd b{display:block;color:var(--ink);font-weight:650;font-size:1.15rem;letter-spacing:-.03em;line-height:1.2}
.rp-foot{flex:none;display:flex;justify-content:space-between;align-items:center;padding:10px 16px;font-size:.8rem;
  color:var(--muted);background:var(--paper)}
.rp-foot a{color:var(--navy-700);font-weight:550;text-decoration:none}
.rp-foot a:hover{text-decoration:underline}
@media (max-height:700px) and (min-width:961px){.mc-legend{display:none}.rp-head{padding:9px 14px}}
@media (max-width:960px){
  .hero{min-height:0}
  .hero-main{grid-template-columns:1fr;padding-top:48px;padding-bottom:48px}
  .rp{height:auto}#hero-map{flex:none;height:300px}
  .hero-strip{height:auto}.hero-strip .wrap{padding:14px var(--gutter)}
}
@media (max-width:640px){.cta-row .btn{flex:1 1 100%}.hero h1{font-size:2.35rem}}
.lg{display:inline-block;flex:none}
.lg-site{width:11px;height:11px;border-radius:50%;background:var(--amber);box-shadow:0 0 0 2px var(--navy-900) inset}
.lg-station{width:10px;height:10px;border-radius:2px;background:var(--navy-800)}
.lg-strong{width:10px;height:10px;border-radius:50%;background:#a33a2b}
.lg-weak{width:10px;height:10px;border-radius:50%;background:#1f4e79}
.lg-path{width:18px;height:4px;border-radius:2px;background:#d9442e}
.lg-warn{width:16px;height:11px;border:1.4px dashed #d68f1f;background:rgba(242,169,59,.15)}
.lg-hail{width:11px;height:11px;border-radius:50%;background:rgba(61,127,194,.25);border:1px solid var(--sky)}
.lg-report{width:8px;height:8px;background:var(--sky);transform:rotate(45deg);margin:0 2px}
.lg-wind{width:9px;height:9px;border-radius:50%;background:#6b4fa0}
.lg-grey{width:8px;height:8px;border-radius:50%;background:#8a94a3}

/* order page */
.order-wrap h1{margin:0 0 8px}
.order-wrap .lede{margin-bottom:24px;font-size:1rem}
.stepper{display:flex;gap:8px;margin:0 0 28px;padding:0;list-style:none;font-size:.82rem;color:var(--faint)}
.stepper li{flex:1;border-top:3px solid var(--rule);padding-top:8px}
.stepper li.on{border-color:var(--amber);color:var(--ink);font-weight:550}
.stepper li.done{border-color:var(--navy-700);color:var(--muted)}
.order-wrap .form-card{box-shadow:var(--shadow);border:1px solid var(--rule)}
.includes{display:flex;flex-wrap:wrap;gap:8px 18px;margin:20px 0 0;padding:0;list-style:none;font-size:.85rem;color:var(--muted)}
.includes li:before{content:"✓ ";color:var(--green);font-weight:700}

/* order form */
.form-card{background:#fff;color:var(--body);border-radius:var(--r-lg);padding:28px;box-shadow:0 24px 60px rgba(0,0,0,.28);
  scroll-margin-top:90px}
.inner .form-card{box-shadow:var(--shadow);border:1px solid var(--rule)}
.form-card h3{font-size:1.3rem;letter-spacing:-.025em;margin-bottom:4px}
.form-card .sub{color:var(--muted);margin:0;font-size:.92rem}
form label{display:block;margin-top:16px;font-weight:550;color:var(--ink);font-size:.92rem}
form input{width:100%;padding:12px 14px;font:inherit;font-size:1rem;color:var(--ink);border:1px solid #c3ccd7;
  border-radius:var(--r-sm);margin-top:6px;background:#fff;transition:border-color .15s,box-shadow .15s}
form input:focus{outline:none;border-color:var(--navy-700);box-shadow:0 0 0 3px rgba(28,53,84,.14)}
form select{width:100%;padding:12px 34px 12px 14px;font:inherit;font-size:1rem;color:var(--ink);border:1px solid #c3ccd7;
  border-radius:var(--r-sm);margin-top:6px;appearance:none;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%235d6b7c' stroke-width='1.5'/%3E%3C/svg%3E") right 14px center no-repeat}
form select:focus{outline:none;border-color:var(--navy-700);box-shadow:0 0 0 3px rgba(28,53,84,.14)}
/* map view toggle (replaces Leaflet's layer control) */
.mapview{display:inline-flex;background:#fff;border-radius:var(--r-sm);box-shadow:0 1px 4px rgba(0,0,0,.25);overflow:hidden}
.mapview button{border:0;background:#fff;font:500 .78rem var(--sans);color:var(--ink);padding:7px 11px;cursor:pointer}
.mapview button+button{border-left:1px solid var(--rule)}
.mapview button[aria-pressed=true]{background:var(--navy-800);color:#fff}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
@media (max-width:640px){.row2{grid-template-columns:1fr;gap:0}}
.form-card .btn{margin-top:22px}
.fine{font-size:.82rem;color:var(--muted);margin:10px 0 0;line-height:1.5}
.fine.warn{color:var(--amber-ink)}.fine.ok{color:var(--green)}
#addr-hint:empty{display:none}
#addr-hint{margin-top:6px}
.err{background:var(--amber-50);border:1px solid #f0cf9c;color:var(--amber-ink);padding:12px 14px;border-radius:var(--r-sm);margin:14px 0 0}
.ac{position:relative}
.ac ul{position:absolute;z-index:1100;left:0;right:0;top:calc(100% + 4px);margin:0;padding:6px;list-style:none;background:#fff;
  border:1px solid var(--rule);border-radius:var(--r-md);box-shadow:0 14px 40px rgba(7,17,31,.16);max-height:300px;overflow:auto}
.ac li{padding:9px 10px;border-radius:var(--r-xs);cursor:pointer;font-size:.93rem;color:var(--ink);line-height:1.35}
.ac li small{display:block;color:var(--faint);font-size:.78rem}
.ac li[aria-selected=true],.ac li:hover{background:var(--navy-100)}
.ac li.attr{cursor:default;font-size:.7rem;color:var(--faint);padding:6px 10px 2px}
.ac li.attr:hover{background:none}
.locate{display:flex;justify-content:space-between;align-items:center;gap:12px;margin:12px 0 8px;flex-wrap:wrap}
.pinned{font-size:.82rem;color:var(--green);display:none;align-items:center;gap:6px}
.pinned.on{display:inline-flex}
#map-wrap{margin-top:4px}
#map{height:260px;border-radius:var(--r-md);border:1px solid var(--rule);background:#e8eef5}
.leaflet-container{font-family:var(--sans)}
.map-loading,.map-loading.leaflet-container{background:linear-gradient(100deg,#e8eef5 40%,#f4f7fa 50%,#e8eef5 60%) 0 0/200% 100%;
  animation:shimmer 1.2s linear infinite}
.map-loading .leaflet-tile-pane{opacity:0}
@keyframes shimmer{to{background-position:-200% 0}}
@media (prefers-reduced-motion:reduce){.map-loading{animation:none}}
.pin{width:22px;height:22px;border-radius:50% 50% 50% 0;background:var(--amber);border:3px solid var(--navy-900);
  transform:rotate(-45deg);box-shadow:0 4px 10px rgba(0,0,0,.35)}

/* questions */
.grid3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}
@media (max-width:960px){.grid3{grid-template-columns:1fr}}
.q{background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);padding:22px;display:flex;flex-direction:column;gap:14px}
.q .vis{background:var(--paper);border:1px solid var(--rule);border-radius:var(--r-md);padding:14px;height:228px;
  display:flex;flex-direction:column;justify-content:center;overflow:hidden}
@media (max-width:960px){.q .vis{height:auto;min-height:0}}
.q .vis svg{width:100%;height:auto;display:block}
.q p{margin:0;color:var(--muted);font-size:.95rem}
.vis-cap{font:500 .72rem/1.3 var(--mono);color:var(--faint);letter-spacing:.02em;margin-top:8px}
.rows{display:grid;gap:8px}
.rowi{display:flex;justify-content:space-between;align-items:center;gap:10px;background:#fff;border:1px solid var(--rule);
  border-radius:var(--r-sm);padding:9px 11px;font-size:.88rem;color:var(--ink)}
.rowi b{font-weight:600}
.chip{font:500 .74rem/1 var(--mono);color:var(--navy-700);background:var(--navy-100);border-radius:var(--r-xs);padding:5px 7px;
  white-space:nowrap}
.inside{display:inline-flex;align-items:center;gap:7px;background:var(--green-50);color:var(--green);font-weight:600;
  font-size:.85rem;border-radius:var(--r-pill);padding:6px 11px;align-self:flex-start;margin-top:10px}
.also{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:28px;color:var(--muted);font-size:.92rem}
.also span.t{background:#fff;border:1px solid var(--rule);border-radius:var(--r-pill);padding:7px 13px;color:var(--ink);font-size:.88rem}
@media (max-width:640px){.also{gap:7px}.also>span:first-child{flex-basis:100%}.also span.t{padding:5px 10px;font-size:.8rem}}

/* compare */
.compare{width:100%;border-collapse:separate;border-spacing:0;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);
  overflow:hidden;font-size:.95rem}
.compare th,.compare td{padding:15px 18px;text-align:left;border-bottom:1px solid var(--rule);vertical-align:middle}
.compare tr:last-child td{border-bottom:0}
.compare thead th{font-weight:600;color:var(--ink);background:var(--paper);font-size:.92rem}
.compare thead th.us{background:var(--navy-900);color:#fff}
.compare td.us{background:#f6f9fc;font-weight:550;color:var(--ink)}
.compare td:first-child{color:var(--ink);font-weight:500;width:34%}
.yes,.no{display:inline-flex;align-items:center;gap:8px}
.yes:before{content:"";width:18px;height:18px;border-radius:50%;flex:none;background:var(--green-50) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 18'%3E%3Cpath d='M5 9.3l2.6 2.6 5.4-5.6' fill='none' stroke='%231f7a4d' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/18px}
.no{color:var(--faint)}
.no:before{content:"";width:18px;height:2px;background:#cfd6de;flex:none;margin:0 0 0 0}
.cmp-cards{display:none}
@media (max-width:960px){.cmp-minor{display:none}}
@media (max-width:640px){
  .compare{display:none}
  .cmp-cards{display:grid;gap:14px}
  .cmp-card{background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);overflow:hidden}
  .cmp-card h3{margin:0;padding:14px 16px;font-size:1rem;background:var(--paper);border-bottom:1px solid var(--rule)}
  .cmp-card.us{border-color:var(--navy-900);box-shadow:0 0 0 1px var(--navy-900)}
  .cmp-card.us h3{background:var(--navy-900);color:#fff}
  .cmp-card ul{list-style:none;margin:0;padding:4px 16px}
  .cmp-card li{display:flex;justify-content:space-between;align-items:center;gap:14px;padding:11px 0;
    border-bottom:1px solid var(--rule);font-size:.93rem}
  .cmp-card li:last-child{border-bottom:0}
  .cmp-card .k{color:var(--muted)}
  .cmp-card .v{text-align:right;color:var(--ink);font-weight:550;flex:none;max-width:48%}
  .cmp-card.us .v{font-weight:600}
}

/* steps */
.steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;counter-reset:s;margin:0;padding:0;list-style:none}
.steps li{display:flex;gap:14px;align-items:flex-start}
.steps li:before{counter-increment:s;content:counter(s);flex:none;display:grid;place-items:center;width:30px;height:30px;
  border-radius:50%;background:var(--navy-800);color:#fff;font-weight:600;font-size:.9rem}
.steps b{display:block;color:var(--ink);font-weight:600}
.steps span{color:var(--muted);font-size:.93rem}
@media (max-width:960px){.steps{grid-template-columns:1fr}}

/* sample gallery */
.gallery{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:18px}
.gallery a{display:block;text-decoration:none;color:var(--muted);font-size:.85rem}
.gallery .thumb{background:#fff;border:1px solid var(--rule);border-radius:var(--r-xs);box-shadow:var(--shadow);overflow:hidden;
  aspect-ratio:8.5/11;transition:transform .15s,box-shadow .15s}
.gallery .thumb img{width:100%;height:100%;object-fit:cover;object-position:top}
.gallery a:hover .thumb{transform:translateY(-3px);box-shadow:0 2px 4px rgba(7,17,31,.08),0 16px 40px rgba(7,17,31,.16)}
.gallery span{display:block;margin-top:10px;font-weight:550;color:var(--ink)}
.actions-row{display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-top:36px}
.actions-row>a:not(.btn){color:var(--navy-700);font-weight:550;font-size:.93rem;margin-left:8px}
.guides-line{margin:10px 0 0;font-size:.9rem;line-height:1.7;color:var(--muted)}.guides-line b{color:var(--ink);font-weight:600}
.guides-line a{color:var(--navy-700)}
@media (max-width:960px){.gallery{grid-template-columns:repeat(3,minmax(0,1fr))}}

/* faq */
.faq{max-width:780px;margin:0 auto}
.faq details{border-bottom:1px solid var(--rule);padding:18px 0}
.faq summary{cursor:pointer;font-weight:550;color:var(--ink);list-style:none;display:flex;justify-content:space-between;gap:16px}
.faq summary::-webkit-details-marker{display:none}
.faq summary:after{content:"+";font-weight:400;font-size:1.4rem;line-height:1;color:var(--faint)}
.faq details[open] summary:after{content:"–"}
.faq p{margin:10px 0 0;color:var(--muted)}

/* closing call to action */
.cta{background:var(--navy-900);color:#aebdcd;text-align:center;padding:88px 0}
.cta h2{color:#fff;margin:0 auto 14px;max-width:30rem}
.cta p{margin:0 auto 28px;max-width:34rem}

/* footer */
footer{background:var(--navy-950);color:#7f93a8;font-size:.85rem;padding:40px 0}
footer .wrap{display:flex;flex-wrap:wrap;gap:20px 40px;justify-content:space-between;align-items:flex-start}
footer a{color:#b6c4d4}
footer p{margin:0 0 8px;max-width:40rem}
footer .links{display:flex;gap:18px;flex-wrap:wrap}

/* inner pages (confirm, status) */
.inner h1{margin:10px 0 18px}
.panel{background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);padding:26px;box-shadow:var(--shadow)}
.panel dl{display:grid;grid-template-columns:8.5rem 1fr;gap:12px 16px;margin:0}
.panel dt{color:var(--muted);font-size:.92rem}.panel dd{margin:0;color:var(--ink)}
@media (max-width:640px){.panel dl{grid-template-columns:1fr;gap:2px}.panel dd{margin-bottom:10px}}
.panel .actions{display:flex;flex-wrap:wrap;gap:12px;margin:24px 0 14px}
#confirm-map{height:220px;border-radius:var(--r-md);border:1px solid var(--rule);margin:0 0 20px;background:#e8eef5}
.status{display:flex;gap:14px;align-items:flex-start}
.status .dot{flex:none;width:12px;height:12px;border-radius:50%;margin-top:7px;background:var(--amber);
  box-shadow:0 0 0 0 rgba(242,169,59,.6);animation:pulse 1.6s infinite}
.status .dot.ok{background:var(--green);animation:none}
.status .dot.bad{background:var(--red);animation:none}
.status p{margin:0 0 8px}
@keyframes pulse{70%{box-shadow:0 0 0 10px rgba(242,169,59,0)}100%{box-shadow:0 0 0 0 rgba(242,169,59,0)}}
.rid{font:500 .92rem var(--mono);color:var(--ink);word-break:break-all}
/* articles: methodology, certified records, guides */
.crumbs{font-size:.85rem;color:var(--muted);margin:0 0 22px}.crumbs a{color:var(--muted)}
.article h1{margin:10px 0 18px}
.article .lede{margin:0 0 8px}
.article .updated{font-size:.82rem;color:var(--faint);margin:0 0 18px}
.article h2{font-size:1.25rem;letter-spacing:-.02em;margin:34px 0 10px}
.article p,.article li{line-height:1.7;color:var(--body)}
.article p{margin:0 0 14px}.article ul{padding-left:1.2rem;margin:0 0 14px}.article li{margin:0 0 6px}
.article .fine{font-size:.88rem;color:var(--muted)}
.ctable{width:100%;border-collapse:collapse;margin:20px 0 14px;font-size:.92rem}
.ctable th,.ctable td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--rule);vertical-align:top}
.ctable th{color:var(--ink);font-weight:600}.ctable td:first-child{color:var(--muted)}
@media (max-width:640px){.ctable{display:block;overflow-x:auto}}
.ctable tr.ours td{background:var(--amber-50)}
@media (max-width:640px){   /* a comparison with long cells: one card per row, the name and price on one line */
  .ctable-stack{display:block;overflow:visible}
  .ctable-stack thead{display:none}
  .ctable-stack tbody{display:block}
  .ctable-stack tr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:3px 12px;padding:12px 0;border-bottom:1px solid var(--rule)}
  .ctable-stack td{padding:0;border:0;background:none!important}
  .ctable-stack td:first-child{color:var(--ink);font-weight:600}
  .ctable-stack td:nth-child(2){color:var(--ink);font-weight:650;text-align:right;white-space:nowrap}
  .ctable-stack td:nth-child(3){grid-column:1/-1;color:var(--muted)}
  .ctable-stack tr.ours{margin:0 -12px;padding:12px;border:0;border-radius:var(--r-md);background:var(--amber-50)}
}
.cta-box{display:flex;gap:18px 24px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin:40px 0 0;
  padding:22px 24px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);box-shadow:var(--shadow)}
.cta-box b{display:block;color:var(--ink);margin:0 0 4px}.cta-box span{color:var(--muted);font-size:.92rem;line-height:1.5}
.cta-box div{flex:1 1 300px}
.glist,.article .glist{list-style:none;padding:0;margin:24px 0 0;display:grid;gap:14px}
.glist a{display:block;padding:20px 22px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);
  text-decoration:none;color:var(--body)}
.glist a:hover{border-color:#c6d0db}
.glist b{display:block;color:var(--ink);font-size:1.08rem;margin:0 0 6px;letter-spacing:-.015em}
.glist span{font-size:.92rem;line-height:1.55}
.more{margin:48px 0 0;padding:28px 0 0;border-top:1px solid var(--rule)}
.more h2{margin-top:0}
/* storm reports */
.sr-wrap section{padding:0}
.sr-intro h1{margin:10px 0 14px}
.sr-intro .lede{margin:0 0 22px}
.sr-checked{font:500 .76rem/1.4 var(--mono);color:var(--faint);margin:-6px 0 12px}
.sr-block{margin:48px 0 0}
.sr-block h2{font-size:1.35rem;letter-spacing:-.02em;margin:0 0 14px}
.sr-head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin:0 0 14px}
.sr-head h2{margin:0}
.sr-note{color:var(--muted);font-size:.92rem;margin:-6px 0 16px;max-width:var(--measure)}
.sr-badge{display:inline-block;flex:none;font:600 .66rem/1 var(--mono);letter-spacing:.05em;text-transform:uppercase;
  border-radius:var(--r-pill);padding:5px 8px;white-space:nowrap}
.sr-badge.pre{background:var(--amber-50);color:var(--amber-ink);border:1px solid #f0cf9c}
.sr-badge.rev{background:var(--green-50);color:var(--green);border:1px solid #bfe0cd}
.sr-tbl{margin-top:28px}
.sr-filters{display:grid;grid-template-columns:minmax(220px,1.6fr) repeat(3,minmax(130px,1fr)) auto;gap:12px;align-items:end;
  padding:16px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg)}
.sr-filters.js{grid-template-columns:minmax(220px,1.6fr) repeat(3,minmax(130px,1fr))}
.sr-fsheet{display:contents}
.sr-filters .sr-fsh,.sr-filters .sr-fsort,.sr-factions .btn-ghost,.sr-filters .sr-fbtn{display:none}
.sr-filters.js .sr-factions{display:none}
.sr-factions{display:flex;gap:10px}
.sr-f{display:flex;flex-direction:column;gap:5px;margin:0;font-weight:400}
.sr-f span{font:500 .68rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.sr-f input,.sr-f select{width:100%;margin:0;padding:10px 12px;font:inherit;font-size:.95rem;color:var(--ink);background:#fff;
  border:1px solid #c3ccd7;border-radius:var(--r-sm);min-height:44px}
.sr-f select{appearance:none;padding-right:30px;background:#fff url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M1 1l4 4 4-4' fill='none' stroke='%235d6b7c' stroke-width='1.5'/%3E%3C/svg%3E") right 12px center no-repeat}
.sr-f input:focus,.sr-f select:focus{outline:none;border-color:var(--navy-700);box-shadow:0 0 0 3px rgba(28,53,84,.14)}
.sr-filters .btn{min-height:44px;padding:10px 18px}
.sr-vh{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.sr-backdrop{position:fixed;inset:0;z-index:1500;background:rgba(7,17,31,.45)}
.sr-fclose{border:0;background:none;font-size:1.6rem;line-height:1;color:var(--muted);cursor:pointer;padding:0 4px}
@media (max-width:960px){.sr-filters,.sr-filters.js{grid-template-columns:1fr 1fr}.sr-fq{grid-column:1/-1}
  .sr-factions{grid-column:1/-1}}
/* phones with JavaScript: search + filter button; the other filters open as a bottom sheet */
@media (max-width:640px){
  .sr-filters.js{grid-template-columns:1fr auto;padding:0;background:none;border:0;align-items:end}
  .sr-filters.js .sr-fq{grid-column:1}.sr-filters.js .sr-fq span{display:none}
  .sr-filters.js .sr-fbtn{display:inline-flex;position:relative;align-items:center;justify-content:center;width:48px;height:44px;
    border:1px solid #c3ccd7;border-radius:var(--r-sm);background:#fff;color:var(--ink);cursor:pointer}
  .sr-fcount{position:absolute;top:-6px;right:-6px;min-width:18px;height:18px;border-radius:var(--r-sm);background:var(--navy-800);
    color:#fff;font:600 .68rem/18px var(--sans);text-align:center;padding:0 4px}
  .sr-filters.js .sr-fsheet{display:none}
  .sr-filters.js.open .sr-fsheet{display:grid;gap:14px;position:fixed;left:0;right:0;bottom:0;z-index:1600;background:#fff;
    padding:16px 18px calc(18px + env(safe-area-inset-bottom));border-radius:var(--r-lg) var(--r-lg) 0 0;box-shadow:0 -10px 40px rgba(7,17,31,.25)}
  .sr-filters.js.open .sr-fsh{display:flex;justify-content:space-between;align-items:center}
  .sr-filters.js.open .sr-f.sr-fsort{display:flex}
  .sr-filters.js.open .sr-factions{display:flex}.sr-filters.js.open .sr-factions .btn{flex:1;display:inline-flex}
}
.sr-count{margin:14px 2px 10px;font-size:.88rem;color:var(--muted)}
.sr-count a{font-weight:550}
.sr-tw{background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);overflow:hidden}
.sr-table{width:100%;border-collapse:collapse;font-size:.94rem}
.sr-table th{text-align:left;font:500 .68rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);
  padding:12px 16px;background:var(--paper);border-bottom:1px solid var(--rule);white-space:nowrap}
.sr-table th a{color:inherit;text-decoration:none}.sr-table th a:hover,.sr-table th a.on{color:var(--ink)}
.sr-table td{padding:12px 16px;border-bottom:1px solid var(--rule);vertical-align:middle}
.sr-table tr:last-child td{border-bottom:0}
.sr-table .sr-cn{text-align:right;white-space:nowrap}
.sr-table td.sr-cn b{display:block;color:var(--ink);font-weight:600}
.sr-table td.sr-cn small{display:block;color:var(--faint);font-size:.76rem}
.sr-table tbody tr{position:relative}
.sr-rl{color:var(--ink);font-weight:600;text-decoration:none}
.sr-rl:after{content:"";position:absolute;inset:0}
.sr-rl:focus-visible{outline:none}.sr-table tbody tr:focus-within{box-shadow:inset 3px 0 0 var(--navy-700)}
.sr-table tbody tr:hover{background:#f7f9fb;cursor:pointer}.sr-table tbody tr:hover .sr-rl{color:var(--navy-700)}
.sr-table tr.sr-on{background:var(--navy-100)}.sr-table tr.sr-on .sr-rl{color:var(--navy-800)}
.sr-table tr.sr-on td:first-child{box-shadow:inset 3px 0 0 var(--navy-700)}
.sr-cd{white-space:nowrap;color:var(--muted);font-variant-numeric:tabular-nums}
.sr-cc .sr-tag,.sr-cc .sr-badge{margin-left:8px}
.sr-table tr.sr-yr th{background:var(--paper);color:var(--ink);font:600 .9rem/1.3 var(--sans);letter-spacing:0;text-transform:none;
  padding:10px 16px}
.sr-table tr.sr-yr th span{color:var(--faint);font-weight:400;font-size:.82rem;margin-left:6px}
/* city page: the city's record (fixed), then the workspace: storm card + list of storm days */
.sr-wrap .sr-record{margin:26px 0 0;padding:14px 16px 16px;background:var(--navy-100);border-radius:var(--r-lg)}
.sr-rk{margin:0 0 10px;font:500 .7rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--navy-700)}
.sr-record .sr-tiles{margin:0;border-color:#d3dde8}
.sr-work{display:grid;grid-template-columns:280px minmax(0,1fr);grid-template-areas:"days storm";gap:24px;
  align-items:start;margin:36px 0 0}
.sr-panel{grid-area:storm;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);box-shadow:var(--shadow);
  overflow:hidden;scroll-margin-top:80px;outline:none}
.sr-panel[aria-busy=true]{opacity:.55;transition:opacity .15s}
.sr-ph{display:flex;flex-wrap:wrap;align-items:flex-end;gap:6px 14px;padding:18px 22px;background:var(--navy-900);color:#fff}
.sr-pk{flex-basis:100%;margin:0;font:500 .7rem/1.3 var(--mono);letter-spacing:.07em;text-transform:uppercase;color:var(--amber)}
.sr-ph h2{color:#fff;font-size:1.45rem;letter-spacing:-.025em;margin:0}
.sr-pills{display:flex;gap:6px;margin-left:auto}
.sr-pill{display:inline-block;font:600 .66rem/1 var(--mono);letter-spacing:.05em;text-transform:uppercase;border-radius:var(--r-pill);
  padding:5px 8px;background:var(--amber);color:#1b1205}
.sr-ph .sr-tag{background:#fbeae7}
.sr-tolatest{color:#cfd9e4;font-size:.85rem;font-weight:550;text-decoration:none;align-self:center}
.sr-tolatest:hover{color:#fff}
.sr-pb{padding:20px 22px 6px}
.sr-pb .sr-tiles{margin:0 0 16px}
.sr-pt{font-size:1rem;margin:20px 0 10px}
.sr-pb .sr-block{margin-top:28px}.sr-pb .sr-block h2{font-size:1.1rem}
.sr-pf{display:grid;grid-template-columns:1fr auto;gap:12px 20px;align-items:center;margin-top:18px;padding:18px 22px;
  background:var(--paper);border-top:1px solid var(--rule)}
.sr-porder b{display:block;color:var(--ink);font-size:.98rem}.sr-porder span{color:var(--muted);font-size:.88rem;line-height:1.5}
.sr-pf .sr-pager{grid-column:1/-1;margin:0;padding-top:12px;border-top:1px solid var(--rule)}
.sr-pf .sr-pager a{color:var(--navy-700)}
.sr-dlist{grid-area:days;position:sticky;top:80px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);overflow:hidden}
.sr-dlist h2{font-size:1rem;margin:0;padding:14px 16px;border-bottom:1px solid var(--rule)}
.sr-dlist h2 span{color:var(--faint);font-weight:400;font-size:.88rem;margin-left:4px}
.sr-dscroll{position:relative;max-height:calc(100vh - 160px);overflow:auto;overscroll-behavior:contain}
.sr-dlist h3{position:sticky;top:0;z-index:1;margin:0;padding:8px 16px;background:var(--paper);font-size:.82rem;
  border-bottom:1px solid var(--rule)}
.sr-dlist h3 span{color:var(--faint);font-weight:400;margin-left:4px}
.sr-dlist ul{list-style:none;margin:0;padding:0}
.sr-dlist li+li{border-top:1px solid var(--rule)}
.sr-dlist a{display:grid;grid-template-columns:1fr auto;gap:2px 8px;padding:10px 16px;text-decoration:none;color:var(--body)}
.sr-dlist a:hover{background:#f7f9fb}
.sr-dlist a[aria-current]{background:var(--navy-100);box-shadow:inset 3px 0 0 var(--navy-700)}
.sr-ld{color:var(--ink);font-weight:600;font-size:.9rem}
.sr-ls{grid-column:1/-1;color:var(--muted);font-size:.82rem}
.sr-dlist .sr-tag{grid-column:2;grid-row:1;align-self:center;font-size:.6rem;padding:4px 6px}
/* the day strip (phones and tablets): chips that scroll sideways, plus "All days" for the full list */
.sr-strip{display:none}
@media (max-width:960px){
  .sr-work{grid-template-columns:1fr;grid-template-areas:"storm" "days";gap:20px;margin-top:24px}
  .sr-dlist{position:static}.sr-dscroll{max-height:none}
  .sr-ph{padding:14px 16px}.sr-ph h2{font-size:1.2rem}.sr-pb{padding:14px 16px 4px}
  .sr-pf{grid-template-columns:1fr;padding:14px 16px}.sr-pf .btn{justify-self:start}
  .sr-strip{display:flex;align-items:center;gap:8px;padding:10px 0 10px 16px;background:var(--navy-800);
    border-top:1px solid rgba(255,255,255,.08)}
  .sr-chips-x{display:flex;gap:8px;overflow-x:auto;scroll-snap-type:x proximity;scrollbar-width:none;flex:1;min-width:0}
  .sr-chips-x::-webkit-scrollbar{display:none}
  .sr-chip{flex:none;scroll-snap-align:center;display:flex;flex-direction:column;gap:1px;padding:7px 11px;border-radius:var(--r-md);
    background:rgba(255,255,255,.08);color:#cfd9e4;text-decoration:none;font-size:.72rem;line-height:1.25}
  .sr-chip b{color:#fff;font-size:.84rem;font-weight:600;white-space:nowrap}
  .sr-chip span{white-space:nowrap}
  .sr-chip.major b:after{content:"";display:inline-block;width:6px;height:6px;border-radius:50%;background:#f07a68;
    margin-left:6px;vertical-align:2px}
  .sr-chip[aria-current]{background:var(--amber);color:#3a2604}.sr-chip[aria-current] b{color:#1b1205}
  .sr-all{flex:none;margin-right:12px;padding:9px 11px;border-radius:var(--r-md);border:1px solid rgba(255,255,255,.25);color:#fff;
    font-size:.78rem;font-weight:600;text-decoration:none;white-space:nowrap}
  /* with JavaScript the full list is a bottom sheet, opened from "All days" */
  .sr-js .sr-dlist{display:none}
  .sr-js .sr-sheet-open .sr-dlist{display:block;position:fixed;top:auto;left:0;right:0;bottom:0;z-index:1600;max-height:80vh;
    padding-bottom:env(safe-area-inset-bottom);
    border-radius:var(--r-lg) var(--r-lg) 0 0;border:0;box-shadow:0 -10px 40px rgba(7,17,31,.25)}
  .sr-js .sr-sheet-open .sr-dscroll{max-height:calc(80vh - 52px)}
  .sr-dlist h2{display:flex;align-items:center;gap:6px}.sr-dlist h2 .sr-fclose{margin-left:auto}
}
@media (max-width:640px){
  .sr-intro .lede{font-size:1rem}
  .sr-wrap .sr-record{margin-top:18px;padding:10px 10px 10px}.sr-rk{margin:0 4px 8px}
  .sr-rk span{display:none}
  .sr-wrap .sr-record .sr-tiles,.sr-wrap .sr-pb .sr-tiles{grid-template-columns:1fr 1fr}   /* 2 x 2: figures stay legible */
  .sr-wrap .sr-record .sr-tiles div,.sr-wrap .sr-pb .sr-tiles div{padding:9px 12px}
  .sr-wrap .sr-record .sr-tiles dt,.sr-wrap .sr-pb .sr-tiles dt{font-size:.6rem;letter-spacing:.04em}
  .sr-wrap .sr-record .sr-tiles dd b,.sr-wrap .sr-pb .sr-tiles dd b{font-size:1.12rem;white-space:nowrap}
  .sr-wrap .sr-record .sr-tiles dd span,.sr-wrap .sr-pb .sr-tiles dd span{display:none}
  .sr-pb .sr-tiles{margin-bottom:12px}
  .sr-pt{margin:14px 0 8px}
}
.sr-st{color:var(--faint);font-size:.82rem;margin:0 8px 0 6px}
.sr-none{color:#c3ccd7}
.sr-empty{padding:28px;text-align:center;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);color:var(--muted)}
.sr-pager{display:flex;justify-content:space-between;align-items:center;margin:14px 2px 0;font-size:.9rem;color:var(--muted)}
.sr-pager a{font-weight:550;text-decoration:none}
/* phones: each row becomes its own card, with space between cards: date and tag, the city, then the figures */
@media (max-width:640px){
  .sr-tw{background:none;border:0;border-radius:0;overflow:visible}
  .sr-table thead{display:none}
  .sr-table{display:block}
  .sr-table tbody{display:grid;gap:12px}
  .sr-table tbody tr{display:grid;grid-template-columns:repeat(3,1fr);background:#fff;border:1px solid var(--rule);
    border-radius:var(--r-lg);box-shadow:0 1px 2px rgba(7,17,31,.04),0 4px 14px rgba(7,17,31,.05);overflow:hidden}
  .sr-table td{display:block;padding:0;border:0}
  .sr-table td.sr-cd{grid-column:1/-1;grid-row:1;padding:14px 16px 0;font:500 .68rem/1.4 var(--mono);letter-spacing:.05em;
    text-transform:uppercase;color:var(--faint)}
  .sr-table td.sr-cc{grid-column:1/-1;grid-row:2;padding:2px 16px 12px;font-size:1.12rem;letter-spacing:-.015em}
  .sr-cc .sr-st{margin-left:5px;font-size:.85rem}
  .sr-cc .sr-tag{position:absolute;top:12px;right:14px;margin:0;font-size:.58rem;padding:3px 6px}
  /* the figures: smaller than the header, inside the same card, under a short inset rule */
  .sr-table td.sr-cn{grid-row:3;text-align:left;padding:10px 0 14px 16px;position:relative}
  .sr-table td.sr-cn:nth-of-type(3):after{content:"";position:absolute;top:0;left:16px;width:calc(300% - 32px);height:1px;
    background:var(--rule)}
  .sr-table td.sr-cn:last-child{padding-right:16px}
  .sr-table td.sr-cn b{font-size:.9rem;font-weight:600}
  .sr-table td.sr-cn small{font-size:.7rem}
  .sr-table td.sr-cn:before{content:attr(data-label);display:block;font:500 .56rem/1.3 var(--mono);letter-spacing:.05em;
    text-transform:uppercase;color:var(--faint);margin-bottom:3px}
  .sr-table tbody tr:hover{background:#fff}.sr-table tbody tr:active{background:#f7f9fb}
}
.sr-tag{display:inline-block;flex:none;font:600 .66rem/1 var(--mono);letter-spacing:.05em;text-transform:uppercase;
  border-radius:var(--r-pill);padding:5px 8px;white-space:nowrap;background:#fbeae7;color:var(--red);border:1px solid #efc4bc}
.sr-chips{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:8px}
.sr-chips a{display:inline-flex;gap:6px;align-items:center;padding:7px 12px;background:#fff;border:1px solid var(--rule);
  border-radius:var(--r-pill);font-size:.88rem;text-decoration:none;color:var(--ink)}
.sr-chips a:hover{border-color:var(--navy-700)}
.sr-chips span{color:var(--faint);font-size:.8rem}
.sr-status{padding:9px 12px;border-radius:var(--r-md);margin:0 0 14px;font-size:.84rem}
.sr-status summary{display:flex;gap:10px;align-items:center;cursor:pointer;list-style:none;color:var(--amber-ink)}
.sr-status summary::-webkit-details-marker{display:none}
.sr-status summary:after{content:"i";flex:none;margin-left:auto;display:grid;place-items:center;width:18px;height:18px;
  border:1.4px solid currentColor;border-radius:50%;font:700 .68rem/1 Georgia,serif;opacity:.75}
.sr-status p{margin:8px 0 0;color:var(--body);line-height:1.5}
.sr-status.pre{background:var(--amber-50);border:1px solid #f0cf9c}
.sr-tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:0 0 8px;background:#fff;border:1px solid var(--rule);
  border-radius:var(--r-lg);overflow:hidden}
.sr-tiles div{padding:14px 16px;border-right:1px solid var(--rule)}
.sr-tiles div:last-child{border-right:0}
.sr-tiles dt{font:500 .66rem/1.3 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint)}
.sr-tiles dd{margin:4px 0 0;color:var(--muted);font-size:.82rem;line-height:1.35}
.sr-tiles dd b{display:block;color:var(--ink);font-size:1.35rem;font-weight:650;letter-spacing:-.03em}
.sr-tiles dd span{display:block}
@media (max-width:640px){.sr-tiles{grid-template-columns:1fr 1fr}.sr-tiles div:nth-child(2){border-right:0}
  .sr-tiles div:nth-child(-n+2){border-bottom:1px solid var(--rule)}}
.sr-map{margin:0 0 16px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);overflow:hidden}
#storm-map{height:400px;background:#e8eef5}
#storm-map .leaflet-tile-pane{filter:grayscale(1) contrast(.92) brightness(1.06)}
#storm-map .leaflet-tooltip{font:500 .76rem/1.35 var(--sans);color:var(--ink);border-radius:var(--r-xs);padding:4px 7px;
  border:1px solid var(--rule);box-shadow:0 2px 8px rgba(0,0,0,.12)}
@media (max-width:640px){#storm-map{height:240px}}
.sr-mleg{display:flex;flex-wrap:wrap;gap:6px 16px;padding:9px 16px;font-size:.78rem;color:var(--muted);
  border-top:1px solid var(--rule)}
.sr-mleg span{display:inline-flex;align-items:center;gap:6px}
.lg-ring{width:14px;height:14px;border-radius:50%;border:1.4px dashed #4b5868}
.sr-panel .sr-list,.sr-group .sr-list{background:#fff;border:1px solid var(--rule);border-radius:var(--r-md)}
.sr-group{margin:0 0 18px;scroll-margin-top:80px}
.sr-gh{display:flex;justify-content:space-between;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 8px}
.sr-gh h3{font-size:1.02rem}
.sr-list{list-style:none;margin:0;padding:0 18px}
.sr-list li{display:grid;grid-template-columns:5.4rem 1fr;gap:12px;padding:12px 0;border-bottom:1px solid var(--rule)}
.sr-list li:last-child{border-bottom:0}
.sr-t{font:500 .82rem/1.55 var(--mono);color:var(--muted);white-space:nowrap}
.sr-list b{color:var(--ink);font-weight:600;display:block;padding-left:16px;position:relative}
.sr-list b:before{content:"";position:absolute;left:0;top:.45em;width:8px;height:8px}
.k-hail b:before{background:var(--sky);transform:rotate(45deg)}
.k-wind b:before{background:#6b4fa0;border-radius:50%}
.k-tornado b:before{background:#d9442e}
.k-grey b:before{background:#8a94a3;border-radius:50%}
.sr-tag.vig-3{background:#fdf0dc;color:#9a5a06;border-color:#f0cf9c}
.sr-pl{display:block;font-size:.9rem;color:var(--ink);padding-left:16px}
.sr-ml{display:block;font-size:.8rem;color:var(--faint);padding-left:16px}
.sr-remark{margin:6px 0 0 16px;font-size:.86rem;color:var(--body);line-height:1.55}
@media (max-width:640px){.sr-list li{grid-template-columns:1fr;gap:2px}.sr-list{padding:0 14px}}
.sr-more{margin:8px 0 0}
.sr-more summary{display:inline-flex;align-items:center;gap:6px;cursor:pointer;list-style:none;font-weight:550;
  font-size:.9rem;color:var(--navy-700);padding:6px 2px}
.sr-more summary::-webkit-details-marker{display:none}
.sr-more summary:before{content:"+";font-weight:400;font-size:1.1rem;line-height:1}
.sr-more[open] summary:before{content:"–"}
.sr-more[open] summary{margin-bottom:8px}
.sr-also{margin:12px 0 0;font-size:.9rem}.sr-also a{font-weight:550;text-decoration:none}
.sr-quote p{margin:0 0 10px}.sr-quote p:last-child{margin:0}.sr-quote .sr-more{margin:6px 0 0}
.sr-quote{margin:0 0 12px;padding:14px 18px;background:#fff;border-left:3px solid var(--navy-700);border-radius:0 var(--r-md) var(--r-md) 0;
  color:var(--body);font-size:.93rem;line-height:1.65}
.sr-src{margin-top:32px}
/* the free check (wxreport/check.py): the form, the box in pages, the result page */
.qcw{container-type:inline-size}
.qc{display:grid;grid-template-columns:minmax(0,1fr);gap:8px;max-width:660px;padding:10px;
  background:#fff;border-radius:var(--r-lg);box-shadow:0 18px 50px rgba(0,0,0,.35);color:var(--body)}
.qc label{display:flex;flex-direction:column;gap:2px;margin:0;padding:9px 13px 7px;border:1px solid var(--rule);border-radius:var(--r-md);
  font:500 .64rem/1.2 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--faint);cursor:text;min-width:0}
.qc label:focus-within{border-color:var(--navy-700);box-shadow:0 0 0 3px rgba(28,53,84,.14)}
.qc input{margin:0;padding:2px 0;border:0;border-radius:0;font:500 1rem/1.35 var(--sans);letter-spacing:0;text-transform:none;
  color:var(--ink);background:transparent;min-width:0}
.qc input:focus{box-shadow:none;outline:none}
.qc input::placeholder{color:#9aa7b6}
.qc .ac ul{left:-14px;right:-14px;text-transform:none;letter-spacing:0;font-family:var(--sans)}
.qc .btn{margin:0;padding:14px 22px;border-radius:var(--r-md);white-space:nowrap}
.qc label.qc-date{position:relative}
.qc .qc-err{grid-column:1/-1;margin:6px 4px 2px;padding:8px 12px;border-radius:var(--r-sm);background:#fbecea;
  font:500 .88rem/1.4 var(--sans);color:var(--red);text-transform:none;letter-spacing:0}
.qc .qc-err[hidden]{display:none}
.qc label.qc-bad{border-color:var(--red);box-shadow:0 0 0 2px rgba(163,58,43,.18)}
.qc-dtext{width:100%;padding-right:22px!important;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%231c3554' stroke-width='1.6' viewBox='0 0 16 16'%3E%3Crect x='2' y='3' width='12' height='11' rx='2'/%3E%3Cpath d='M2 6.5h12M5.5 1.5v3M10.5 1.5v3'/%3E%3C/svg%3E") right center/16px no-repeat!important;cursor:pointer}
.qc-cal{position:absolute;z-index:1100;top:calc(100% + 6px);right:0;width:300px;padding:12px;background:#fff;border:1px solid var(--rule);
  border-radius:var(--r-lg);box-shadow:0 18px 50px rgba(10,22,40,.28);font:400 .9rem/1.2 var(--sans);letter-spacing:0;text-transform:none;
  color:var(--ink);cursor:default}
.qc-cal[hidden]{display:none}
.qc-cal-head{display:flex;align-items:center;gap:6px;margin-bottom:8px}
.qc-cal-head select{flex:1;min-width:0;margin:0;padding:6px 8px;border:1px solid var(--rule);border-radius:var(--r-sm);background:#fff;
  font:500 .9rem var(--sans);color:var(--ink);text-transform:capitalize}
.qc-cal-head select.qc-cal-y{flex:0 0 78px}
.qc-cal-nav{flex:0 0 30px;height:30px;margin:0;padding:0;border:0;border-radius:var(--r-sm);background:none;font-size:1.3rem;line-height:1;
  color:var(--navy-700);cursor:pointer}
.qc-cal-nav:hover{background:var(--navy-100)}
.qc-cal-grid{display:grid;grid-template-columns:repeat(7,1fr);gap:2px;text-align:center}
.qc-cal-grid span{padding:4px 0;font:500 .66rem/1.4 var(--mono);color:var(--faint);text-transform:uppercase}
.qc-cal-grid button{height:34px;margin:0;padding:0;border:0;border-radius:var(--r-sm);background:none;font:500 .9rem var(--sans);color:var(--ink);
  cursor:pointer}
.qc-cal-grid button:hover:not([disabled]){background:var(--navy-100)}
.qc-cal-grid button:focus-visible{outline:2px solid var(--navy-700);outline-offset:-2px}
.qc-cal-grid button[aria-pressed=true]{background:var(--navy-700);color:#fff}
.qc-cal-grid button[disabled]{color:#c4ccd6;cursor:default}
.qc-cal-foot{display:flex;align-items:center;justify-content:space-between;margin-top:6px;padding-top:8px;border-top:1px solid var(--rule)}
.qc-cal-foot .qc-cal-ok{padding:7px 18px;border:0;border-radius:var(--r-sm);background:var(--amber);font:600 .88rem var(--sans);color:var(--ink);
  text-decoration:none;cursor:pointer}
.qc-cal-foot .qc-cal-ok:hover{background:var(--amber);filter:brightness(.96)}
.qc-cal-foot .qc-cal-ok[disabled]{opacity:.45;cursor:default}
.qc-cal-foot .qc-cal-y1{margin:0;padding:6px 8px;border:0;border-radius:var(--r-sm);background:none;font:500 .85rem var(--sans);
  color:var(--navy-700);text-decoration:underline;text-underline-offset:3px;text-decoration-color:rgba(28,53,84,.35);cursor:pointer}
.qc-cal-foot .qc-cal-y1:hover{background:var(--navy-100)}
.qc-under{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;margin-top:14px;font-size:.88rem;color:#8fa3b8}
.qc-under a{color:#e4ebf3;text-decoration:underline;text-decoration-color:rgba(255,255,255,.35);text-underline-offset:4px}
.qc-under a.qc-direct{color:#8fa3b8;text-decoration-color:rgba(143,163,184,.4)}
.qc-box,.qc-plain{box-shadow:none;border:1px solid #f0d39f;max-width:none}
.qcbox{margin:4px 0 18px;padding:16px 18px 18px;border-radius:var(--r-lg);background:var(--amber-50);border:1px solid #f3d7a6;
  text-align:left;scroll-margin-top:90px}
.qcbox>b{display:block;color:var(--ink);font-size:1.02rem;margin:0 0 2px}
.qcbox>p{margin:0 0 12px;color:var(--muted);font-size:.88rem;line-height:1.5}
.qcbox.qc-page{padding:18px;margin-top:22px}
.na-form{display:flex;gap:10px;align-items:flex-end;margin:0 0 10px}.na-form label{flex:1;min-width:0;margin:0}
.na-form input{width:100%;box-sizing:border-box}.na-form .btn{min-height:48px;white-space:nowrap}
.na-form .na-hp{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}
.sr-now{display:flex;gap:16px;align-items:center;justify-content:space-between;margin:0 0 22px;padding:14px 18px;
  border-radius:var(--r-lg);background:var(--amber-50);border:1px solid #f3d7a6}
.sr-now b{color:var(--ink);font-size:1.05rem}.sr-now p{margin:2px 0 0;font-size:.92rem;line-height:1.5;max-width:var(--measure)}
.sr-now .btn{flex:none}
/* French storm pages (markets/fr/live.py, storm_pages.py): what is happening now, one line a storm, another place */
.sr-wrap .st-now{padding:18px 20px 20px;border-radius:var(--r-lg);background:#fff;border:1px solid var(--rule);border-top:5px solid #5aa27b;margin:0 0 32px;box-shadow:var(--shadow)}
.sr-wrap .st-now.l0{border-top-color:var(--navy-700)}.sr-wrap .st-now.l2{border-top-color:#f0c419}.sr-wrap .st-now.l3{border-top-color:#ee7f1b}.sr-wrap .st-now.l4{border-top-color:#cf2f2f}
.st-k{display:flex;flex-wrap:wrap;justify-content:space-between;gap:2px 12px;white-space:nowrap;font-size:.82rem;color:var(--muted);margin:0 0 10px}
.st-k>span{font-weight:600;color:var(--ink)}.st-src{color:var(--muted)}
.st-cols{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px 20px;align-items:center}
.st-now h2{font-size:1.6rem;letter-spacing:-.02em;line-height:1.2;margin:0 0 6px}
.st-now h3{font-size:1.05rem;margin:0 0 6px}.st-now p{margin:0;line-height:1.5}.st-w{color:var(--ink);font-weight:550}
.st-now i{display:inline-block;width:12px;height:12px;border-radius:50%;background:#5aa27b;margin-right:8px}
.st-now i.v2{background:#f0c419}.st-now i.v3{background:#ee7f1b}.st-now i.v4{background:#cf2f2f}
.st-warn{list-style:none;margin:8px 0 0;padding:0;display:grid;grid-template-columns:auto auto 1fr;gap:5px 0;font-size:.95rem;line-height:1.4}
.st-warn li{display:grid;grid-template-columns:subgrid;grid-column:1/-1;align-items:baseline}.st-warn span:last-child{padding-left:20px;color:var(--muted)}
.st-now h2+.st-warn li:first-child span:nth-child(2){color:var(--ink);font-weight:600}
.st-facts{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:20px;margin:0}
.st-facts div{padding-left:20px;border-left:1px solid var(--rule)}.st-facts dt{font-size:.88rem;color:var(--muted)}
.st-facts dd{margin:2px 0 0;font-size:1.35rem;font-weight:650;letter-spacing:-.01em;line-height:1.25;color:var(--ink)}
.st-boxes{margin-top:20px;align-items:stretch}
.st-do,.st-hook{display:flex;flex-direction:column;padding:16px 18px;border-radius:var(--r-md);border:1px solid var(--rule)}
.st-do{background:#f7f9fb}.st-do ul{margin:0 0 12px;padding-left:18px;font-size:.95rem;line-height:1.65}.st-do .fine{margin-top:auto;font-size:.84rem}
.st-hook{background:var(--amber-50);border-color:#f3d7a6}.st-hook p{font-size:.95rem}.st-hook>div{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;margin-top:auto;padding-top:12px}
.st-hook .qcw{flex:1 1 100%}.st-hook>div>.btn{margin:0}.st-hook .fine{font-size:.84rem}.st-hook:only-child{grid-column:1/-1}
.st-more{padding-top:14px}.st-next{margin-top:18px}.st-next h3{margin:0}.st-next .st-warn{margin-top:4px}
.st-own{margin-top:16px;font-size:.92rem}.st-own summary{cursor:pointer;color:var(--ink);text-decoration:underline;text-underline-offset:3px}
.st-own div{margin-top:10px;display:grid;gap:8px;max-width:var(--measure)}
.sr-dlist .sr-pill{justify-self:start;align-self:flex-start}.sr-check{margin:0 0 18px}.sr-check a{display:inline-flex;align-items:center;min-height:44px;font-weight:550;color:var(--ink)}
.st-hist{margin:0 0 16px}.st-hist h2{margin:0 0 4px;font-size:1.4rem;letter-spacing:-.02em}.st-hist p{margin:0;color:var(--muted)}
.st-find{margin:0 0 20px;max-width:560px}.st-find>label{display:block;font-weight:550;color:var(--ink);margin:0 0 8px}
.st-fr{display:flex;gap:8px;align-items:stretch}.st-fr .ac{flex:1;min-width:0}
.st-fr input{width:100%;box-sizing:border-box;height:50px;margin:0;font-size:1rem}.st-fr .btn{height:50px;margin:0}
.st-near{display:inline-flex;gap:8px;align-items:center;min-height:44px;margin:6px 0 0;padding:0;border:0;background:none;color:var(--ink);font:inherit;
  font-weight:550;cursor:pointer}.st-near span{text-decoration:underline;text-underline-offset:3px}.st-near[hidden]{display:none}
.st-msg{margin:8px 0 0;font-size:.9rem;color:var(--red)}
.st-l b{color:var(--ink);font-weight:600}.st-l small{color:var(--muted);font-size:.84rem}
.st-v{color:var(--ink);font-weight:650;font-size:1.1rem;font-variant-numeric:tabular-nums;white-space:nowrap}
.st-v small{font-weight:450;font-size:.8rem;color:var(--muted)}
.st-tabs{display:flex;gap:4px;padding:3px;background:var(--navy-100);border-radius:var(--r-sm)}
.st-tabs a{padding:8px 12px;border-radius:var(--r-xs);font-size:.88rem;color:var(--muted);text-decoration:none}
.st-tabs a[aria-current]{background:#fff;color:var(--ink);font-weight:550}
.st-days{list-style:none;margin:0;padding:0;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);overflow:hidden}
.st-days li+li{border-top:1px solid var(--rule)}
.st-gap+.qcbox{margin-top:40px}
.st-days li>*{display:flex;justify-content:space-between;align-items:center;gap:14px;padding:12px 16px;text-decoration:none;color:var(--body)}
.st-days a:hover{background:#f7f9fb}
.st-days .st-l small{display:block;margin:1px 0 0;line-height:1.4}.st-tags{display:flex;gap:6px}.st-tags .sr-tag{margin-top:6px}
.st-hail{background:var(--navy-100);color:var(--navy-800)}
.st-none{margin:28px 0 20px}
@media (max-width:960px){.st-cols{grid-template-columns:1fr}}
@media (max-width:640px){.sr-now,.na-form{flex-direction:column;align-items:stretch}.sr-wrap .st-now{padding:14px 16px 16px}.st-facts{gap:16px}.st-facts dd{font-size:1.1rem}.st-facts div:first-child{padding-left:0;border-left:0}.st-warn span:last-child{padding-left:12px}.st-hook .btn{display:flex;justify-content:center;flex:1 1 100%}}
.cta .qcbox{max-width:760px;margin:0 auto}
.cta-check .qc{margin:0 auto;text-align:left;max-width:760px}
.hero-check{margin-top:clamp(20px,4vh,32px)}
/* Every check form (hero, page boxes, bottom of pages, result page) sizes itself to the room it has, not to the screen:
   narrow, the fields stack; from 380 px the address and date share a row and the button takes the next; from 500 px
   it is one slim bar, fields split by a rule, the button inside it. */
/* Narrow, inside a coloured box: no white frame around the fields, which already have their own. */
@container (max-width:379px){
  .qc-box,.qc-plain{padding:0;background:none;border:0}
  .qc-box label,.qc-plain label{background:#fff}
}
@container (min-width:380px){
  .qc{grid-template-columns:minmax(0,1fr) 150px;gap:0;padding:5px;border-radius:var(--r-lg);align-items:stretch}
  .qc label{border:0;border-radius:var(--r-md);padding:8px 14px 6px;gap:1px}
  .qc label+label{position:relative}
  .qc label+label::before{content:"";position:absolute;left:0;top:10px;bottom:10px;width:1px;background:var(--rule)}
  .qc label:focus-within{box-shadow:none;background:var(--navy-100)}
  .qc label:focus-within::before{opacity:0}
  .qc input{padding:0;font-size:.98rem}
  .qc label.qc-date{padding-right:10px}
  .qc .btn{grid-column:1/-1;margin:5px 0 0;padding:12px}
}
@container (min-width:500px){
  .qc{grid-template-columns:minmax(0,1fr) 150px auto}
  .qc .btn{grid-column:auto;margin:0 0 0 5px;padding:0 18px}
}
.qc-sticky{position:fixed;left:0;right:0;bottom:0;z-index:900;display:flex;align-items:center;gap:10px;padding:10px 14px;
  background:var(--navy-900);color:#e4ebf3;font-size:.88rem;box-shadow:0 -6px 20px rgba(0,0,0,.2)}
.qc-sticky .btn{margin-left:auto;padding:10px 14px;font-size:.88rem}
.qc-sticky[hidden]{display:none}
@media (min-width:641px){.qc-sticky{display:none!important}}
.vr-head h1{margin:6px 0 4px}
.vr-head>p:last-child{margin:0;color:var(--muted);max-width:var(--measure)}
.vr-verdict{display:flex;gap:14px;align-items:flex-start;margin:22px 0 16px;padding:18px 20px;border-radius:var(--r-lg);
  background:#fbeae7;border:1px solid #f0cfc8}
.vr-verdict .dot{flex:none;width:12px;height:12px;border-radius:50%;background:var(--red);margin-top:8px;
  box-shadow:0 0 0 5px rgba(163,58,43,.15)}
.vr-verdict b{display:block;color:var(--ink);font-size:1.2rem;letter-spacing:-.02em}
.vr-verdict span{color:var(--body);font-size:.98rem}
.vr-wind{background:var(--amber-50);border-color:#f3d7a6}.vr-wind .dot{background:var(--amber);box-shadow:0 0 0 5px rgba(242,169,59,.2)}
/* Under a yes verdict: what it means for a claim, three steps, the report button (check.Result.claim). */
section.vr-claim{margin:0 0 18px;padding:18px 20px;background:#fff;border:1px solid var(--rule);border-left:4px solid var(--amber);
  border-radius:var(--r-lg);display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:32px;align-items:center}
.vr-claim>*{grid-column:1}
.vr-claim>.btn{grid-column:2;grid-row:1/5}
.vr-claim h2{margin:0 0 4px;font-size:1.12rem;letter-spacing:-.01em;color:var(--ink)}
.vr-claim>p{margin:0 0 12px;color:var(--body);font-size:.96rem;line-height:1.5}
.vr-claim ol{margin:0;padding:0;list-style:none;counter-reset:s;display:flex;flex-wrap:wrap;gap:8px 24px}
.vr-claim li{counter-increment:s;display:flex;gap:10px;align-items:center;font-size:.94rem;color:var(--ink)}
.vr-claim li::before{content:counter(s);flex:none;display:grid;place-items:center;width:24px;height:24px;border-radius:50%;
  background:var(--amber-50);border:1px solid #f3d7a6;color:var(--amber-ink);font:600 .78rem/1 var(--mono)}
.vr-claim .fine{margin:10px 0 0;color:var(--muted);font-size:.82rem;line-height:1.45}
.vr-calm{background:var(--green-50);border-color:#cfe6d9}.vr-calm .dot{background:var(--green);box-shadow:0 0 0 5px rgba(31,122,77,.15)}
.vr-none{background:var(--navy-100);border-color:#d3dde8}.vr-none .dot{background:var(--navy-700);box-shadow:0 0 0 5px rgba(28,53,84,.12)}
section.vr-why{margin:0 0 20px;padding:14px 16px;border:1px solid var(--rule);border-radius:var(--r-md);background:#fff}
.vr-why h2{margin:0 0 10px;font-size:.95rem;font-weight:600;color:var(--ink)}
.vr-why-opts{display:flex;flex-wrap:wrap;gap:8px}
.vr-why-opt{font:inherit;font-size:.88rem;color:var(--ink);background:var(--navy-100);border:1px solid transparent;
  border-radius:var(--r-md);padding:8px 12px;min-height:40px;cursor:pointer}
.vr-why-opt:hover{border-color:var(--navy-700)}
.vr-why-opt[aria-pressed=true]{background:var(--navy-700);color:#fff}
.vr-why-done{margin:10px 0 0;color:var(--muted);font-size:.86rem}
.vr-days-w h2{margin:0 0 8px;font:500 .7rem/1.3 var(--mono);letter-spacing:.07em;text-transform:uppercase;color:var(--faint)}
.vr-days{display:flex;gap:8px;margin:0 0 20px}
.vr-days a{flex:1;display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:10px 14px;border:1px solid var(--rule);
  border-radius:var(--r-md);background:#fff;text-decoration:none;color:var(--muted);font-size:.85rem}
.vr-days a b{color:var(--ink);font-size:1rem;white-space:nowrap}
.vr-days a b i{font-style:normal}
.vr-days a[aria-current]{border-color:var(--navy-700);box-shadow:inset 0 0 0 1px var(--navy-700);background:var(--navy-100)}
.vr-grid{display:grid;grid-template-columns:minmax(0,1fr) 340px;gap:20px;align-items:start;margin:0 0 20px}
/* The free answer drawn as page 1 of the report: real address, date and free figures; the paid figures blurred. */
.vr-doc{position:relative;background:#fff;border:1px solid #d9dfe6;border-radius:var(--r-md);overflow:hidden;
  box-shadow:0 2px 4px rgba(7,17,31,.05),0 16px 36px rgba(7,17,31,.10)}
.vr-doc-top{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 20px;border-bottom:2px solid var(--navy-900)}
.vr-doc-brand{display:flex;align-items:center;gap:8px;font:650 .8rem/1 var(--sans);letter-spacing:.06em;text-transform:uppercase;color:var(--navy-900)}
.vr-doc-tag{padding:4px 10px;border-radius:var(--r-pill);background:var(--amber-50);border:1px solid #f3d7a6;
  font:600 .74rem/1.2 var(--sans);color:#8a5a0b}
.vr-doc-in{padding:16px 20px 0}
.vr-doc-in:last-child{padding-bottom:20px}
.vr-doc h2{font-size:1.15rem;letter-spacing:-.02em;margin:0 0 12px}
.vr-doc-meta{display:grid;grid-template-columns:5.5rem minmax(0,1fr);gap:6px 12px;margin:0 0 16px;font-size:.92rem;line-height:1.4}
.vr-doc-meta div{display:contents}
.vr-doc-meta dt{color:var(--muted)}
.vr-doc-meta dd{margin:0;color:var(--ink);font-weight:550;overflow-wrap:anywhere}
.vr-doc .sr-tiles{margin:0;border:1px solid var(--rule);border-radius:var(--r-sm);box-shadow:none}
.vr-doc .sr-tiles dd b{font-size:1.2rem;white-space:nowrap}   /* "190–200 km/h" on one line */
.vr-locked{position:relative;padding:18px 20px 16px}
.vr-locked h3{font-size:1rem;margin:0 0 4px;color:var(--ink)}
.vr-locked>p{margin:0 0 6px;color:var(--muted);font-size:.88rem}
.vr-rows{position:relative}
.vr-locked .sr-list{margin:0;padding:0}
.vr-blur{filter:blur(4px);user-select:none;pointer-events:none}
/* The strongest gust as a range on a line, with the thresholds marked (check.Scale). */
.vr-scale{margin:18px 0 0}
.vr-scale h3{font-size:1rem;margin:0 0 10px;color:var(--ink)}
.vr-track{position:relative;height:12px;border-radius:var(--r-pill);background:var(--navy-100)}
.vr-track i{position:absolute;top:0;bottom:0}
.vr-fill{left:0;border-radius:var(--r-pill) 0 0 var(--r-pill);opacity:.35}
.vr-band{border-radius:3px}
.vr-scale-lo :is(.vr-fill,.vr-band){background:var(--green)}
.vr-scale-mid :is(.vr-fill,.vr-band){background:var(--amber)}
.vr-scale-hi :is(.vr-fill,.vr-band){background:var(--red)}
.vr-track .vr-tick{top:-4px;bottom:-4px;width:2px;margin-left:-1px;background:var(--navy-900)}
.vr-scale ul{display:flex;flex-wrap:wrap;gap:4px 20px;margin:10px 0 0;padding:0;list-style:none;font-size:.88rem;color:var(--muted)}
.vr-scale li b{color:var(--ink);font-weight:600}
/* rows of the preview: the figure and place on the left, the (withheld) time on the right, also on phones */
.vr-doc .sr-list li{grid-template-columns:minmax(0,1fr) auto;gap:0 12px;padding:10px 0}
.vr-doc .sr-list li>div{grid-column:1;grid-row:1}
.vr-doc .sr-list .sr-t{grid-column:2;grid-row:1;text-align:right}
.vr-doc .sr-ml{display:inline;padding-left:6px}
.vr-doc .sr-pl{display:inline}
.vr-doc .sr-list b{margin-bottom:1px}
.vr-more{margin:4px 0 0;font-size:.88rem;font-weight:550;color:var(--navy-700)}
.vr-buy{position:sticky;top:20px}
.vr-buy{background:var(--navy-900);color:#c9d5e3;border-radius:var(--r-lg);padding:22px;box-shadow:var(--shadow)}
.vr-buy .k{margin:0;font:500 .66rem/1.3 var(--mono);letter-spacing:.07em;text-transform:uppercase;color:var(--amber)}
.vr-buy h2{color:#fff;font-size:1.25rem;letter-spacing:-.02em;margin:6px 0 10px}
.vr-buy ul{margin:0 0 18px;padding:0;list-style:none;font-size:.9rem}
.vr-buy li{display:flex;gap:9px;padding:5px 0}
.vr-buy li:before{content:"";flex:none;width:6px;height:6px;margin-top:9px;border-radius:50%;background:var(--amber)}
.vr-buy .btn{width:100%;padding:15px 18px}
.vr-buy .fine{margin:12px 0 0;font-size:.8rem;color:#8fa3b8;line-height:1.5}
.vr-buy .fine a{color:#e4ebf3}
.vr-buy-soft .btn{background:#fff;color:var(--ink)}
.vr-buy-wide{position:static;display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:12px 36px;align-items:center}
.vr-buy-wide ul{columns:2;column-gap:28px;margin:0}
.vr-buy-wide li{break-inside:avoid}
.vr-buy-wide .vr-ba .fine{margin-top:10px}
.vr-loading{padding:26px 24px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);margin:22px 0 0}
.vr-loading b{display:block;color:var(--ink);font-size:1.1rem}
.vr-bar{height:6px;margin:14px 0 16px;border-radius:var(--r-pill);background:var(--navy-100);overflow:hidden}
.vr-bar i{display:block;height:100%;width:35%;border-radius:var(--r-pill);background:var(--amber);animation:vr-bar 1.4s ease-in-out infinite}
@keyframes vr-bar{0%{transform:translateX(-100%)}100%{transform:translateX(290%)}}
.vr-loading ol{margin:0;padding:0 0 0 18px;color:var(--muted);font-size:.9rem;line-height:1.8}
.vr-loading li.on{color:var(--ink);font-weight:550}.vr-loading li.done{color:var(--faint)}
.vr-again{margin:20px 0 0;padding:16px 20px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg)}
.vr-again summary{cursor:pointer;color:var(--navy-700);font-weight:550}
.vr-again[open] summary{margin-bottom:12px}
.vr-again .qc{max-width:none;box-shadow:none}
.vr-sticky{position:fixed;left:0;right:0;bottom:0;z-index:900;display:flex;align-items:center;gap:12px;
  padding:10px 12px calc(10px + env(safe-area-inset-bottom)) 16px;background:var(--navy-900);box-shadow:0 -6px 20px rgba(0,0,0,.2);
  transition:transform .2s ease}
.vr-sticky[hidden]{display:flex;transform:translateY(110%);visibility:hidden}
.vr-sticky div{min-width:0;display:flex;flex-direction:column;color:#fff;font-size:.92rem;line-height:1.3}
.vr-sticky b{font-weight:600}
.vr-sticky span{color:#8fa3b8;font-size:.8rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.vr-sticky .btn{flex:none;margin-left:auto;min-height:46px;padding:0 16px;font-size:.95rem}
body.vr-bar-on footer{padding-bottom:84px}
body:has(:is(input,select,textarea):focus) .vr-sticky{display:none}   /* the keyboard is up */
@media (min-width:641px){.vr-sticky{display:none!important}}
@media (max-width:960px){
  .vr-head h1{font-size:1.5rem;line-height:1.2;letter-spacing:-.025em}
  .vr-head>p:last-child{font-size:.9rem}
  .vr-verdict{margin:16px 0 14px;padding:14px 16px;gap:12px}
  .vr-verdict b{font-size:1.08rem;line-height:1.3;margin-bottom:4px}
  .vr-verdict span{display:block;font-size:.92rem;line-height:1.45}
  section.vr-claim{padding:16px;margin-bottom:16px;display:block}
  .vr-claim ol{display:grid;margin-bottom:16px}
  .vr-claim .btn{display:block;width:100%;text-align:center;box-sizing:border-box}
  .vr-wrap:has(.vr-doc) .vr-head>p:last-child{display:none}   /* the date and sources are on the preview */
  .vr-grid{grid-template-columns:minmax(0,1fr);gap:16px}
  .vr-doc-top{padding:11px 16px}
  .vr-doc-in{padding:14px 16px 0}
  .vr-doc h2{font-size:1.05rem;margin-bottom:10px}
  .vr-doc-meta{grid-template-columns:4.6rem minmax(0,1fr);font-size:.9rem;margin-bottom:14px}
  .vr-doc .sr-tiles div{padding:10px 12px}
  .vr-doc .sr-tiles dt{font-size:.68rem}
  .vr-doc .sr-tiles dd b{font-size:1.15rem;white-space:nowrap}
  .vr-doc .sr-tiles dd span{font-size:.78rem}
  .vr-locked{padding:16px 16px 14px}
  .vr-locked .sr-list li:nth-child(n+4){display:none}
  /* the report button right under the preview, on the page's own background: the preview is the pitch */
  .vr-buy{position:static;background:none;box-shadow:none;padding:0;color:var(--body);display:flex;flex-direction:column}
  .vr-buy .vr-bt{display:contents}
  .vr-buy .k,.vr-buy h2{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
  .vr-buy .vr-ba{order:1}
  .vr-buy ul{order:2;margin:14px 0 0;padding:14px 16px;background:#fff;border:1px solid var(--rule);border-radius:var(--r-lg);font-size:.92rem;color:var(--ink)}
  .vr-buy li{padding:4px 0}
  .vr-buy li:before{width:16px;height:16px;margin-top:2px;background:var(--green-50) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath d='M4 8.2l2.6 2.6L12 5.4' fill='none' stroke='%231f7a4d' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") center/16px no-repeat}
  .vr-buy .btn{min-height:54px;font-size:1.05rem}
  .vr-buy .fine{color:var(--muted);text-align:center;margin-top:10px}
  .vr-buy .fine a{color:var(--navy-700)}
  .vr-buy-soft .btn{background:var(--navy-900);color:#fff}
  .vr-buy-wide{display:flex}.vr-buy-wide ul{columns:1}
  .vr-days{gap:6px}
  .vr-days a{flex:1 1 0;min-width:0;flex-direction:column;gap:2px;padding:10px;min-height:44px}
  .vr-days a b{white-space:normal;font-size:.92rem}
  .vr-days a b span{display:block;white-space:nowrap}
  .vr-days a b i{display:none}
  .vr-again{padding:0}
  .vr-again summary{padding:14px 16px;min-height:48px;box-sizing:border-box}
  .vr-again[open]{padding-bottom:14px}.vr-again[open] summary{margin-bottom:4px}
  .vr-again .qcw{padding:0 12px}
}
/* ===== Phone base (docs/mobile-guide.md). Two breakpoints only: phone <=640px, tablet <=960px. =====
   Every phone rule for a shared component lives here, after the component's own rules, so a page never writes
   its own phone CSS. The JavaScript half (static/phone.js) builds the tabs, the compare switch, "show all", the
   picture-strip counter and the action bar; without it every block still shows, stacked. */
.m-seg,.m-count,.m-showall,.m-bar,.m-jump,.step-next{display:none}
@media (max-width:640px){
  :root{--section:32px;--section-head:14px}
  body{font-size:16px}
  h2{font-size:1.45rem;line-height:1.14}
  .eyebrow{font-size:.72rem}
  /* sections: 40px apart, title 16px above its content */
  section,.rs{padding:var(--section) 0}
  .section-head,.rs .section-head{margin-bottom:var(--section-head);gap:8px}
  .section-head .lede{font-size:.98rem}
  /* hero: one screen. Eyebrow, title, the lede's first sentence, the form, one trust line. */
  .hero-main{padding-top:24px;padding-bottom:28px;gap:24px}
  .hero h1{font-size:2.05rem;line-height:1.05;margin:10px 0 12px}
  .hero .lede{font-size:1rem;margin:0}
  .lede-more,.hero .assure,.hero-strip,.rh-up,.qc-under a.qc-direct{display:none}
  .hero-check{margin-top:18px}
  .qc-under{margin-top:12px}
  /* the sample card (map or chart) is a desktop picture: on phones the sample is the pages section further down */
  .hero .rp{display:none}
  /* tabs (.m-tabs, built by phone.js from [data-tabs]) */
  .m-seg{display:flex;gap:3px;padding:3px;margin:0 0 12px;background:var(--navy-100);border-radius:var(--r-sm)}
  .m-seg button{flex:1 1 0;min-width:0;min-height:40px;margin:0;padding:4px 6px;border:0;border-radius:var(--r-xs);background:none;
    font:500 .86rem/1.2 var(--sans);color:var(--muted);cursor:pointer}
  .m-seg button[aria-selected=true]{background:#fff;color:var(--ink);box-shadow:0 1px 2px rgba(7,17,31,.12)}
  .m-tabs>:not(.m-on){display:none}
  .grid3{gap:0}.q{padding:14px;gap:10px}.q .vis{padding:10px}.q .vis svg{max-height:120px}.q h3{font-size:1.02rem;margin:0}
  .q p{font-size:.92rem;line-height:1.5}
  .also{display:block;margin-top:14px;font-size:.88rem;line-height:1.5}
  .also span.t{display:inline;padding:0;border:0;background:none;font-size:inherit;color:var(--body)}
  .also span.t+span.t:before{content:" · ";color:var(--faint)}
  .also>span:first-child{margin-right:4px}
  /* row list: report cards, who uses it, related guides */
  .rt-grid,.rt-three,.rt-compact{display:grid;grid-template-columns:1fr;gap:0;background:#fff;border:1px solid var(--rule);
    border-radius:var(--r-lg);overflow:hidden}
  .rt-card{display:grid;grid-template-columns:56px minmax(0,1fr) 16px;grid-template-rows:auto auto;column-gap:12px;align-items:center;
    padding:10px 12px;min-height:72px;border:0;border-radius:0;background:none;box-shadow:none;transform:none!important;
    background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%238a96a5' stroke-width='2' viewBox='0 0 24 24'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") right 12px center no-repeat}
  .rt-card+.rt-card{border-top:1px solid var(--rule)}
  .rt-card:hover{box-shadow:none;background-color:var(--paper)}
  .rt-ph{display:contents}
  .rt-ph:after{content:none}
  .rt-ph img{grid-column:1;grid-row:1/3;width:56px;height:56px;border-radius:var(--r-sm);transform:none!important}
  .rt-ph b,.rt-compact .rt-ph b{position:static;grid-column:2;grid-row:1;align-self:end;color:var(--ink);font-size:.98rem;line-height:1.3}
  .rt-body,.rt-compact .rt-body{grid-column:2;grid-row:2;align-self:start;display:block;padding:0;font-size:.86rem}
  .rt-text,.rt-compact .rt-text{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;min-height:0;
    color:var(--muted);font-weight:400;line-height:1.35}
  .rt-when,.rt-link{display:none}
  .rt-credit{margin-top:8px;font-size:.68rem;line-height:1.4}
  .rs-who,.glist,.rs-guides .glist,.article .glist{display:grid;grid-template-columns:1fr;gap:0;background:#fff;border:1px solid var(--rule);
    border-radius:var(--r-lg);overflow:hidden}
  .rs-who li{padding:12px 14px;border:0;border-radius:0;background:none}
  .rs-who li+li,.glist li+li{border-top:1px solid var(--rule)}
  .rs-who h3{font-size:.98rem;margin:0}
  .rs-who p{margin:2px 0 0;font-size:.88rem;line-height:1.45}
  .glist a,.rs-guides .glist a{padding:12px 36px 12px 14px;border:0;border-radius:0;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='none' stroke='%238a96a5' stroke-width='2' viewBox='0 0 24 24'%3E%3Cpath d='M9 6l6 6-6 6'/%3E%3C/svg%3E") right 12px center no-repeat}
  .glist b{font-size:.98rem;margin:0 0 2px}
  .glist span{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2;overflow:hidden;font-size:.86rem;line-height:1.4;color:var(--muted)}
  .rs-guides{margin-top:28px;padding-top:20px}
  /* compare: one table; phone.js shows our column and one other at a time (.m-off hides the rest) */
  .compare{display:table;font-size:.86rem}
  .compare{font-size:.82rem;line-height:1.35}
  .compare th,.compare td{padding:8px 6px;vertical-align:top}
  .compare td:first-child{width:auto;padding-left:12px}
  .compare thead th{font-size:.78rem;line-height:1.25}
  .compare .m-off{display:none}
  .compare .yes:before,.compare .no:before{width:16px;height:16px;background-size:16px}
  .cmp-cards{display:none!important}
  /* steps, lists */
  .steps{gap:10px}.steps li{gap:12px}.steps li:before{width:26px;height:26px;font-size:.8rem}
  .steps span{display:block;font-size:.9rem;line-height:1.45}
  .rc-list{margin-top:14px;gap:8px}
  .rs-pages{max-width:300px}
  .rs-limits{padding:2px 16px}.rs-limits li{padding:11px 0 11px 22px}
  /* fold and show all */
  .faq details{padding:12px 0}.faq p{font-size:.93rem}
  .m-hide{display:none!important}
  .m-showall{display:inline-flex;align-items:center;min-height:44px;margin:14px 0 0;padding:0 18px;border:1px solid var(--rule);
    border-radius:var(--r-pill);background:#fff;font:500 .9rem var(--sans);color:var(--ink);cursor:pointer}
  /* picture strip: the only sideways scroller */
  .gallery{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;padding:4px var(--gutter) 6px;scrollbar-width:none;
    margin:0 calc(-1 * var(--gutter));scroll-padding:0 var(--gutter)}
  .gallery::-webkit-scrollbar{display:none}
  .gallery a{flex:0 0 46%;scroll-snap-align:start}
  .rs .md-pages{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;padding:4px var(--gutter) 6px;scrollbar-width:none;
    margin:0 calc(-1 * var(--gutter));scroll-padding:0 var(--gutter)}
  .rs .md-pages::-webkit-scrollbar{display:none}
  .rs .md-pages a{flex:0 0 42%;scroll-snap-align:start}
  .m-count{display:flex;align-items:center;justify-content:space-between;margin:8px 0 0;font-size:.86rem;color:var(--muted)}
  .m-count span{display:flex;gap:8px}
  .m-count button{width:40px;height:40px;margin:0;padding:0;border:1px solid var(--rule);border-radius:50%;background:#fff;color:var(--ink);
    font-size:1.1rem;cursor:pointer}
  .actions-row{margin-top:16px}
  /* closing band: a line and one button back to the hero form (when the page has one) */
  .cta{padding:var(--section) 0}
  .cta p{margin-bottom:14px;font-size:.95rem}
  .m-hero-form .cta-check .qcw{display:none}
  .m-hero-form .cta-check .m-jump{display:flex;width:100%;max-width:420px;margin:0 auto}
  /* action bar */
  .m-bar{display:flex;position:fixed;left:8px;right:8px;bottom:calc(8px + env(safe-area-inset-bottom,0px));z-index:900;align-items:center;
    gap:10px;padding:10px 10px 10px 14px;border-radius:var(--r-md);background:var(--navy-900);color:#e4ebf3;font-size:.86rem;line-height:1.3;
    box-shadow:0 8px 28px rgba(7,17,31,.35);transition:transform .2s,opacity .2s}
  .m-bar b{display:block;color:#fff;font-size:.92rem}
  .m-bar .btn{flex:none;margin-left:auto;padding:11px 16px;font-size:.92rem}
  .m-bar[data-off]{transform:translateY(130%);opacity:0;pointer-events:none}
  /* cards that explain who a report is for, or the alternatives: compact, one column */
  .rs .md-uses,.rs .md-others{grid-template-columns:minmax(0,1fr);gap:8px}
  .rs .md-steps{margin-top:16px;gap:10px}.rs .md-inside{margin-top:18px;padding-top:16px;gap:6px}
  #map{height:180px}
  .rs .md-uses li,.rs .md-others div{padding:14px 16px}
  .rs .md-uses p,.rs .md-others p{font-size:.9rem;line-height:1.5}
  /* step form: one field first, Continue opens the rest (phone.js) */
  [data-step-form] .step-rest,[data-step-form]>h2{display:none}
  [data-step-form] .step-next{display:flex;margin-top:4px}
  .rs .md-order>.intro .md-steps{display:none}   /* the steps repeat what the step form now shows */
  .rs .md-order{row-gap:18px}
  /* sections left to desktop: a report page's related guides, the multi-day "other ways" cards */
  .rs-guides,section:has(.md-others){display:none}
  /* footer: compact */
  footer{padding:24px 0 28px;font-size:.82rem}
  footer p{margin-bottom:6px;line-height:1.5}
  footer .wrap{gap:14px}
  footer .links{gap:2px 18px}
  footer .links a{display:inline-flex;align-items:center;min-height:32px}
}
@media (prefers-reduced-motion:reduce){.m-bar{transition:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;scroll-behavior:auto}}
"""

LOGO = mark_svg(28)
PIN_ICON = ('<svg width="14" height="14" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22s7-6.6 7-12a7 7 0 1 0-14 0c0 '
            '5.4 7 12 7 12z" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="10" r="2.5" '
            'fill="currentColor"/></svg>')


# Umami (self-hosted at stats.huntingapps.io, cookieless). The edge Caddy serves it on our own origin at /u/script.js
# and /u/api/send. Set once at start-up by configure_analytics(); empty means no tracker (development, tests).
# analytics.js loads first: it holds the scrub that runs on every payload, and the click events.
ANALYTICS = ""


_UMAMI: tuple[str, str] | None = None   # (website id, host) once configured


def configure_analytics(website_id: str, base_url: str) -> None:
    global ANALYTICS, _UMAMI
    host = base_url.split("//", 1)[-1].split("/", 1)[0].split(":", 1)[0]
    ok = bool(re.fullmatch(r"[0-9a-f-]{36}", website_id or ""))
    _UMAMI = (website_id, host) if ok else None
    ANALYTICS = "" if not ok else (
        f'<script defer src="{asset("analytics.js")}"></script>'
        f'<script defer src="/u/script.js" data-website-id="{website_id}" data-domains="{escape(host, quote=True)}" '
        'data-exclude-hash="true" data-before-send="weScrub"></script>')


def _private_tracker() -> str:
    """Umami on a private order page: auto-track off, so no page view is sent, and weScrub replaces the page address
    (it holds the order token) with a fixed one (/order/confirm or /orders/paid). Same browser, so Umami ties the
    events to the visit's campaign tags."""
    website_id, host = _UMAMI
    return (f'<script defer src="{asset("analytics.js")}"></script>'
            f'<script defer src="/u/script.js" data-website-id="{website_id}" data-domains="{escape(host, quote=True)}" '
            'data-auto-track="false" data-exclude-hash="true" data-before-send="weScrub"></script>')


def checkout_beacon(oid: str, market: str) -> str:
    """The confirm-and-pay page: "order_confirm" once per order when it is first shown, "checkout_start" when Pay is
    pressed (pressed, not paid: "purchase" says paid)."""
    if not _UMAMI:
        return ""
    data = json.dumps({"market": market})
    key = json.dumps("we_confirm_" + oid)
    return (_private_tracker() + '<script>addEventListener("load",function(){try{var k=' + key + ';'
            'if(!window.umami)return;if(!localStorage.getItem(k)){umami.track("order_confirm",' + data + ');'
            'localStorage.setItem(k,"1")}document.addEventListener("submit",function(e){'
            'if(/\\/(checkout|paiement)$/.test(e.target.getAttribute("action")||""))'
            'umami.track("checkout_start",' + data + ')},true)}catch(e){}});</script>')


def purchase_beacon(oid: str, amount_cents: int | None, currency: str | None, market: str) -> str:
    """The one Umami event on the status page: "purchase", with revenue and currency for Umami's Revenue and
    Attribution reports, sent once per order (localStorage) when its status page first shows a confirmed payment."""
    if not _UMAMI or not amount_cents:
        return ""
    data = json.dumps({"revenue": round(amount_cents / 100, 2), "currency": (currency or "USD").upper(),
                       "market": market})
    key = json.dumps("we_paid_" + oid)
    return (_private_tracker() + '<script>addEventListener("load",function(){try{var k=' + key + ';'
            'if(localStorage.getItem(k)||!window.umami)return;'
            'umami.track("purchase",' + data + ');localStorage.setItem(k,"1")}catch(e){}});</script>')


def layout(title: str, body: str, refresh: int | None = None, *, description: str, nav: str, footer: str,
           map_assets: bool = False, url: str = "", index: bool = False, jsonld: list | None = None, lang: str = "en",
           home: str = "/", alternates: list[tuple[str, str]] | None = None,
           og_image: str = "/static/sample-p1.webp", locale: str = "") -> str:
    """The page shell every market shares; the market gives its header links (nav), footer and default description.
    url: the page's canonical absolute URL (public pages only). index=False marks the page noindex, which is the
    default so personal pages (orders, status) never reach a search index. Only public pages (with a url) carry the
    analytics tracker: order and status pages hold the order token in their address. locale: og:locale when the
    language alone doesn't say the country (Belgium: fr_BE, nl_BE)."""
    meta = f'<meta http-equiv="refresh" content="{refresh}">' if refresh else ""
    if url:
        origin = url[:url.index("/", url.index("//") + 2)] if url.count("/") > 2 else url
        meta += (f'<link rel="canonical" href="{escape(url, quote=True)}"><meta property="og:url" '
                 f'content="{escape(url, quote=True)}"><meta property="og:image" content="{origin}{og_image}">')
    for hreflang, href in alternates or ():   # hreflang: only between pages that are true equivalents
        meta += f'<link rel="alternate" hreflang="{hreflang}" href="{escape(href, quote=True)}">'
    if locale or lang == "fr":
        meta += f'<meta property="og:locale" content="{locale or "fr_FR"}">'

    meta += '<meta name="robots" content="index,follow">' if index else '<meta name="robots" content="noindex">'
    for block in jsonld or ():
        meta += ('<script type="application/ld+json">' + json.dumps(block, separators=(",", ":")).replace("</", "<\\/")
                 + "</script>")
    desc = escape(description, quote=True)
    return f"""<!doctype html><html lang="{lang}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">{meta}
<title>{escape(title)}</title><meta name="description" content="{desc}">
<meta property="og:title" content="{escape(title, quote=True)}"><meta property="og:description" content="{desc}">
<meta property="og:type" content="website"><meta property="og:site_name" content="{BRAND}">
<meta name="twitter:card" content="summary_large_image"><meta name="theme-color" content="#0b1a2e">
<link rel="icon" href="{FAVICON}"><link rel="apple-touch-icon" href="/static/apple-touch-icon.png">{FONTS}
{MAP_ASSETS if map_assets else ""}{ANALYTICS if url else ""}<style>{CSS}</style></head><body>
<header class="top"><div class="wrap"><a class="brand" href="{home}">{LOGO}<span>{BRAND}</span></a>
<nav>{nav}</nav></div></header>
<main>{_phone_lede(body)}</main>{footer}<script defer src="{asset("phone.js")}"></script></body></html>"""


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-ÖØ-Þ0-9«\"(])")


def _split_lede(m: re.Match) -> str:
    text = m.group(2)
    cut = _SENTENCE_END.search(text)
    if not cut:
        return m.group(0)
    head, rest = text[:cut.start()], text[cut.end():]
    if head.count("<") != head.count(">") or head.count("<a") != head.count("</a>"):   # never split inside a tag or link
        return m.group(0)
    return f'{m.group(1)}<p class="lede">{head} <span class="lede-more">{rest}</span></p>'


_HERO_LEDE = re.compile(r'(<section class="hero.{0,3000}?)<p class="lede">(.*?)</p>', re.S)
_SECTION_LEDE = re.compile(r'(<div class="section-head[^"]*">(?:(?!</div>).){0,600}?)<p class="lede">(.*?)</p>', re.S)


def _phone_lede(body: str) -> str:
    """Ledes on a phone: the first sentence only, for the hero's lede and every section title's lede
    (docs/mobile-guide.md). The rest is wrapped in .lede-more, which the phone CSS hides, so a hero fits one screen
    and a section starts with its point, without a second copy of the text."""
    body = _HERO_LEDE.sub(_split_lede, body, count=1)
    return _SECTION_LEDE.sub(_split_lede, body)


CHEVRON = ('<svg width="10" height="10" viewBox="0 0 10 10" aria-hidden="true"><path d="M1.5 3.5 5 7l3.5-3.5" fill="none" '
           'stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>')


def _dropdown(name: str, links: str) -> str:
    """<details>, like the phone menu: opens and closes without JavaScript."""
    return f'<details class="ndrop"><summary>{name}{CHEVRON}</summary><div class="ndrop-panel">{links}</div></details>'


GLOBE = ('<svg width="15" height="15" viewBox="0 0 16 16" aria-hidden="true"><g fill="none" stroke="currentColor" '
         'stroke-width="1.3"><circle cx="8" cy="8" r="6.5"/><path d="M1.5 8h13M8 1.5c-2.2 2.4-2.2 10.6 0 13M8 1.5c2.2 '
         '2.4 2.2 10.6 0 13"/></g></svg>')
def _region_panel(current: str, lang: str, here_urls: dict | None) -> str:
    """Every market as rows of the same shape: code, name, and its languages as a small switch. Each country runs on
    its own public government data, so each is its own edition (wxreport.markets.MARKETS, in order).
    here_urls: language → the address of the page being shown in each of the current market's languages (its
    counterparts); None for the market's home pages."""
    from .markets import LANGUAGE_NAMES, MARKETS, WORDS, home_paths
    t = WORDS(lang)
    check = '<span class="rg-check" aria-hidden="true">✓</span>'
    rows = []
    for m in MARKETS.values():
        here = m.code == current
        urls = (here_urls or home_paths(m)) if here else home_paths(m)
        main_url = urls[lang] if here and lang in urls else urls[m.languages[0]]
        name = t(f"market.{m.code}")
        cur = ' aria-current="page"' if here else ""
        seg = "".join(f'<a href="{urls[c]}" hreflang="{c}" lang="{c}"{" class=\"on\"" if here and lang == c else ""}>'
                      f'{LANGUAGE_NAMES[c]}</a>' for c in m.languages)
        rows.append(f'<div class="rg-row{" here" if here else ""}"><a class="rg-main" href="{main_url}" '
                    f'hreflang="{m.languages[0]}"{cur}><span class="rg-code">{m.code.upper()}</span><b>{name}</b>'
                    f'{check if here else ""}</a><div class="rg-lang" role="group" aria-label="'
                    f'{t("region.language")} · {name}">{seg}</div></div>')
    return f'<p class="rg-h">{t("region.heading")}</p>' + "".join(rows)


def region_switch(current: str, lang: str = "en", here_urls: dict | None = None) -> str:
    """The header's region picker, at the right end of the header (a section of the phone menu: region_menu)."""
    from .markets import MARKETS, WORDS
    m = MARKETS[current]
    code = m.code.upper() + ("" if lang == m.languages[0] else f" · {lang.upper()}")
    label = WORDS(lang)("region.heading")
    return (f'<details class="ndrop nregion"><summary aria-label="{label}: {code}">{GLOBE}<span>{code}</span>{CHEVRON}'
            f'</summary><div class="ndrop-panel">{_region_panel(current, lang, here_urls)}</div></details>')


def region_menu(current: str, lang: str = "en", here_urls: dict | None = None) -> str:
    return f'<div class="rg-menu">{_region_panel(current, lang, here_urls)}</div>'


NAV_SCRIPT = """<script>document.addEventListener("click",function(e){document.querySelectorAll(".mnav[open],.ndrop[open]").forEach(
function(m){if(!m.contains(e.target)||e.target.closest("a"))m.removeAttribute("open")})});
document.addEventListener("keydown",function(e){if(e.key!=="Escape")return;var m=document.querySelector(
".mnav[open],.ndrop[open]");if(m){m.removeAttribute("open");m.querySelector("summary").focus()}});</script>"""


def inner(body: str) -> str:
    return f'<div class="page page-form inner">{body}</div>'


def status_block(kind: str, title: str, text: str) -> str:
    dot = {"wait": "", "ok": " ok", "bad": " bad"}[kind]
    return f'<div class="status"><span class="dot{dot}"></span><div><p><b>{title}</b></p>{text}</div></div>'

