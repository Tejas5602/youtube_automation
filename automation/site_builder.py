"""
Site Builder — Privacy Policy + Terms + Home page generate karta hai.
Ye pages GitHub Pages par host hote hain: permanent, free, kabhi band nahi.

Usage:
  python3 automation/site_builder.py

Output: docs/index.html, docs/privacy.html, docs/terms.html, docs/404.html
"""
import os
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"

CHANNEL_NAME = "Kahani Ka Pitara"
CHANNEL_URL = "https://www.youtube.com/@kahanikapitara-bytejas"
# Zero-click hosting: jsDelivr GitHub par se seedha serve karta hai.
# Koi setting, koi click, koi Pages enable nahi karna padta.
SITE_URL = "https://cdn.jsdelivr.net/gh/Tejas5602/youtube_automation@main/docs"
SITE_URL_PAGES = "https://tejas5602.github.io/youtube_automation"
EMAIL = "kahanikapitara@gmail.com"
UPDATED = "29 December 2026"

CSS = """
:root{--bg:#12101a;--card:#1b1826;--line:#2e2940;--gold:#ffc64a;--text:#e9e6f2;
--dim:#9a94b0;--accent:#8c5adc}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,
"Segoe UI",Roboto,sans-serif;line-height:1.75;font-size:16px}
.wrap{max-width:820px;margin:0 auto;padding:32px 22px 80px}
header{border-bottom:1px solid var(--line);padding-bottom:18px;margin-bottom:28px}
h1{color:var(--gold);font-size:30px;letter-spacing:.5px;margin-bottom:6px}
h2{color:var(--gold);font-size:19px;margin:30px 0 10px}
h3{color:var(--text);font-size:16px;margin:20px 0 8px}
p,li{color:#d8d4e6;margin-bottom:10px}
ul,ol{padding-left:22px;margin-bottom:14px}
a{color:var(--gold);text-decoration:none}
a:hover{text-decoration:underline}
.meta{color:var(--dim);font-size:13px}
nav{margin-bottom:24px}
nav a{margin-right:16px;font-size:14px;font-weight:600}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;
padding:20px 22px;margin:16px 0}
.btn{display:inline-block;background:var(--gold);color:#1a1206;font-weight:700;
padding:12px 22px;border-radius:8px;margin-top:10px}
.btn:hover{text-decoration:none;opacity:.9}
footer{margin-top:44px;padding-top:18px;border-top:1px solid var(--line);
color:var(--dim);font-size:13px}
.tag{display:inline-block;background:#241d33;border:1px solid var(--line);
border-radius:999px;padding:4px 12px;margin:4px 6px 4px 0;font-size:13px}
"""


def page(title, body, active=""):
    def nav_item(href, label, key):
        cls = ' style="color:#ffc64a"' if key == active else ""
        return f'<a href="{href}"{cls}>{label}</a>'

    return f"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — {CHANNEL_NAME}</title>
<meta name="description" content="{CHANNEL_NAME} — Hindi horror, moral aur mythology kahaniya. Har raat 8 baje nayi kahani.">
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
<h1>{CHANNEL_NAME}</h1>
<p class="meta">Hindi Horror • Moral • Mythology — Har Raat Ek Nayi Kahani</p>
<nav>
{nav_item("index.html", "Home", "home")}
{nav_item("privacy.html", "Privacy Policy", "privacy")}
{nav_item("terms.html", "Terms of Service", "terms")}
<a href="{CHANNEL_URL}" target="_blank" rel="noopener">YouTube →</a>
</nav>
</header>
{body}
<footer>
<p><strong>{CHANNEL_NAME}</strong> — Har Raat Ek Nayi Kahani</p>
<p><a href="{CHANNEL_URL}">{CHANNEL_URL}</a> • <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p class="meta">Last updated: {UPDATED}</p>
</footer>
</div>
</body>
</html>"""


def build_index():
    body = f"""
<div class="card">
<h2 style="margin-top:0">Kahani Ka Pitara</h2>
<p>Har raat 8 baje ek nayi Hindi kahani — dar bhi, seekh bhi.</p>
<p>
<span class="tag">Horror</span>
<span class="tag">Moral</span>
<span class="tag">Mythology</span>
<span class="tag">Panchtantra</span>
</p>
<a class="btn" href="{CHANNEL_URL}" target="_blank" rel="noopener">YouTube par dekho</a>
</div>

<h2>Hamari Kahaniya</h2>
<ul>
<li><strong>Horror (Darawni)</strong> — chudail, bhoot, purani haveli, sunsaan raasta</li>
<li><strong>Moral (Seekh wali)</strong> — Nagin Ma, Panchtantra, mehnat aur imaandari</li>
<li><strong>Mythology (Dharmik)</strong> — Ramayan, Mahabharat, Shiv-Parvati katha</li>
</ul>

<h2>Kab aati hai nayi kahani?</h2>
<p>Har raat <strong>8:00 baje (IST)</strong> — nayi kahani.</p>
<p>Har kahani original likhi jaati hai, har kahani kaalpanik hai, aur har kahani ke
end mein ek seekh hoti hai.</p>

<h2>Contact</h2>
<p>Kahani suggestion ya business inquiry: <a href="mailto:{EMAIL}">{EMAIL}</a></p>

<h2>Legal</h2>
<ul>
<li><a href="privacy.html">Privacy Policy</a> — kaunsi information collect hoti hai</li>
<li><a href="terms.html">Terms of Service</a> — website aur content use karne ke niyam</li>
</ul>
"""
    return page("Home", body, "home")


def build_privacy():
    body = f"""
<h2 style="margin-top:0">Privacy Policy</h2>
<p class="meta">Last updated: {UPDATED}</p>

<p>Welcome to {CHANNEL_NAME} ("we", "our", "us"). We operate this website at
<a href="{SITE_URL}">{SITE_URL}</a> and the YouTube channel
<a href="{CHANNEL_URL}">{CHANNEL_NAME}</a>. This Privacy Policy explains what
information we collect, how we use it, and your choices.</p>

<h2>1. Information We Collect</h2>

<h3>1.1 Information you provide</h3>
<ul>
<li><strong>Email / contact:</strong> If you email us, we receive your email address and
the content of your message, used only to reply to you.</li>
<li><strong>YouTube comments:</strong> If you comment on our videos, YouTube collects your
comment and public username under its own privacy policy.</li>
</ul>

<h3>1.2 Information collected automatically</h3>
<ul>
<li><strong>Cookies:</strong> GitHub Pages (our host) and YouTube may use cookies to
remember preferences, measure traffic and serve relevant content.</li>
<li><strong>Analytics:</strong> We receive aggregate, anonymous data such as views, watch
time and country-level location.</li>
<li><strong>Log data:</strong> Browser type, anonymised IP address, date and time of visit,
collected by our hosting provider.</li>
</ul>

<h3>1.3 Information from third parties</h3>
<ul>
<li><strong>YouTube / Google:</strong> watch history, likes and subscriptions are collected
by YouTube under the Google Privacy Policy.</li>
<li><strong>Google AdSense (if enabled):</strong> may use cookies to show personalised ads.</li>
</ul>

<h2>2. How We Use Information</h2>
<ul>
<li>To provide, maintain and improve our stories and this website</li>
<li>To respond to your emails and comments</li>
<li>To understand which stories viewers enjoy most</li>
<li>To display relevant advertising on YouTube and on this site</li>
<li>To comply with legal obligations</li>
</ul>

<h2>3. How We Share Information</h2>
<p>We do <strong>not</strong> sell your personal information. We share data only with:</p>
<ul>
<li><strong>Google / YouTube</strong> — for video hosting, analytics and advertising</li>
<li><strong>GitHub</strong> — our static site host, which processes access logs</li>
<li><strong>Legal authorities</strong> — where required by applicable law</li>
</ul>

<h2>4. Cookies</h2>
<p>You can disable cookies in your browser settings. Disabling cookies may affect some
site functionality. We do not set any first-party tracking cookies of our own.</p>

<h2>5. Children's Privacy</h2>
<p>Our content is intended for a general audience. We do not knowingly collect personal
information from children under 13. If you believe a child has provided us personal
information, contact us and we will delete it promptly.</p>

<h2>6. Data Retention</h2>
<p>Emails are kept only as long as needed to handle your query. Aggregate analytics data
contains no personal identifiers and may be retained indefinitely.</p>

<h2>7. Data Security</h2>
<p>We rely on the security infrastructure of Google and GitHub. No method of transmission
over the internet is completely secure, but we take reasonable steps to protect your
information. We never ask for your passwords.</p>

<h2>8. Your Rights</h2>
<p>You may request access to, correction of, or deletion of any personal information you
have sent us. Email us and we will respond within 30 days.</p>

<h2>9. Third-Party Links</h2>
<p>This site links to YouTube and possibly other platforms. Once you leave our site, the
privacy policy of that platform applies.</p>

<h2>10. Changes to This Policy</h2>
<p>We may update this policy. Changes are posted on this page with a revised
"Last updated" date. Continued use of the site means you accept the updated policy.</p>

<h2>11. Contact</h2>
<p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a><br>
YouTube: <a href="{CHANNEL_URL}">{CHANNEL_URL}</a><br>
Website: <a href="{SITE_URL}">{SITE_URL}</a></p>
"""
    return page("Privacy Policy", body, "privacy")


def build_terms():
    body = f"""
<h2 style="margin-top:0">Terms of Service</h2>
<p class="meta">Last updated: {UPDATED}</p>

<h2>1. Acceptance of Terms</h2>
<p>By accessing this website (<a href="{SITE_URL}">{SITE_URL}</a>) or the YouTube channel
<a href="{CHANNEL_URL}">{CHANNEL_NAME}</a>, you agree to these Terms of Service. If you do
not agree, please do not use our services.</p>

<h2>2. Description of Service</h2>
<p>{CHANNEL_NAME} is a Hindi-language storytelling channel that publishes original
fictional stories (horror, moral and mythology) as audio-visual videos on YouTube. This
website provides information about the channel and links to our content.</p>

<h2>3. Intellectual Property</h2>
<ul>
<li>All stories, scripts, narration, thumbnails and original visuals published by
{CHANNEL_NAME} are original works created by us.</li>
<li>Mythological and folk tales (Ramayan, Mahabharat, Panchtantra) are in the public
domain. Our retellings in our own words are our original expression.</li>
<li>You may not copy, reproduce, redistribute, re-upload or use our content for commercial
purposes without written permission.</li>
<li>YouTube, Google, GitHub and Google Sites are trademarks of their respective owners.</li>
</ul>

<h2>4. Fictional Content Disclaimer</h2>
<p>All stories are <strong>fictional</strong> and created for entertainment purposes. Any
resemblance to real persons, events or places is coincidental. Stories are not factual
accounts, news, or professional advice of any kind.</p>

<h2>5. Viewer Responsibilities</h2>
<ul>
<li>Use this website and our content for lawful purposes only.</li>
<li>Do not attempt to disrupt our services, scrape our content at scale, or violate
YouTube's Terms of Service or Community Guidelines.</li>
<li>Do not submit false or misleading information through contact channels.</li>
</ul>

<h2>6. Third-Party Services</h2>
<p>Our videos are hosted on YouTube (Google LLC) and this website is hosted on GitHub Pages.
By using our services you also agree to their respective terms and privacy policies. We are
not responsible for third-party websites or services.</p>

<h2>7. Advertisements</h2>
<p>Our channel and website may display advertisements served by Google AdSense and YouTube.
Advertisers are solely responsible for the content of their advertisements. We do not
endorse any advertiser or product.</p>

<h2>8. Disclaimer of Warranties</h2>
<p>This website and our content are provided "as is" and "as available", without warranties
of any kind, whether express or implied.</p>

<h2>9. Limitation of Liability</h2>
<p>To the maximum extent permitted by law, {CHANNEL_NAME} shall not be liable for any
indirect, incidental, special or consequential damages arising from your use of this website
or our content.</p>

<h2>10. Changes to These Terms</h2>
<p>We may update these Terms at any time. Continued use of the site after changes are posted
constitutes acceptance of the updated Terms.</p>

<h2>11. Governing Law</h2>
<p>These Terms are governed by the laws of India. Any dispute is subject to the exclusive
jurisdiction of the courts of India.</p>

<h2>12. Contact</h2>
<p>Email: <a href="mailto:{EMAIL}">{EMAIL}</a><br>
YouTube: <a href="{CHANNEL_URL}">{CHANNEL_URL}</a></p>
"""
    return page("Terms of Service", body, "terms")


def build_404():
    body = f"""
<div class="card">
<h2 style="margin-top:0">Page nahi mila</h2>
<p>Ye page exist nahi karta.</p>
<a class="btn" href="index.html">Home par jao</a>
</div>
"""
    return page("404", body)


def main():
    DOCS.mkdir(exist_ok=True)
    files = {
        "index.html": build_index(),
        "privacy.html": build_privacy(),
        "terms.html": build_terms(),
        "404.html": build_404(),
    }
    for name, html in files.items():
        path = DOCS / name
        path.write_text(html, encoding="utf-8")
        print(f"  ✅ docs/{name} ({len(html):,} bytes)")

    # GitHub Pages ko .nojekyll chahiye taaki _ wale paths block na hon
    (DOCS / ".nojekyll").write_text("")
    print("  ✅ docs/.nojekyll")
    print(f"\n📁 Site ready: {DOCS}")
    print(f"   URL (live, zero setup): {SITE_URL}/index.html")


if __name__ == "__main__":
    main()
