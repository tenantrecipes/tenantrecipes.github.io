"""The one Weekly Brief signup form (Buttondown embed) used on every page.

Every placement (page box, mid-guide box, footer, Ignite hub, PDF block on the check tools) renders its
<form> through render_newsletter_form(), so the endpoint, hidden fields, accessibility attributes and
button text are defined once. Only the metadata__source tag and the layout variant differ per placement.
Change the form here and rebuild (python3 build.py); the change then applies to every page.
"""
from html import escape as E
import site_config as C

# Layout variants: extra class on the <form>, button class. The look of each variant lives in assets/style.css.
VARIANTS = {
    "box": ("", "btn p"),            # page box (.news), mid-guide box (.nm)
    "footer": (" sf-cta-f", "sf-cta-b"),  # compact footer box (dark footer background)
    "ignite": (" ig-sub-form", "btn ig-btn"),  # Ignite hub box (own Ignite styling)
    "pdf": (" tr-pdf-nl-f", "btn p"),  # beside "Download as PDF" on the check tools
}


def render_newsletter_form(source, *, field_id, variant="box", labelledby=None, guard=False):
    """Return the Buttondown embed <form>.

    source:     metadata__source tag, exactly as tracked in Buttondown (e.g. "footer", "mid-guide-x", "pdf-tool-x").
    field_id:   id of the email input (unique per page; the hidden label points to it).
    variant:    one of VARIANTS (layout only).
    labelledby: optional id of a heading that labels the form.
    guard:      True adds the "not live yet" submit guard while BUTTONDOWN_USERNAME is still the placeholder.
    """
    extra, btn = VARIANTS[variant]
    user = E((getattr(C, "BUTTONDOWN_USERNAME", "") or "").strip())
    attrs = f' aria-labelledby="{E(labelledby)}"' if labelledby else ""
    if guard and (C.BUTTONDOWN_USERNAME or "").strip() in ("", "BUTTONDOWN_USERNAME"):
        attrs += " onsubmit=\"alert('Newsletter signup is not live yet: set BUTTONDOWN_USERNAME in site_config.py.');return false\""
    return (f'<form class="bd-form{extra}" action="https://buttondown.com/api/emails/embed-subscribe/{user}" method="post" target="_blank"{attrs}>'
            f'<label class="sr" for="{E(field_id)}">Email address</label>'
            f'<input id="{E(field_id)}" type="email" name="email" required autocomplete="email" placeholder="you@company.com">'
            '<input type="hidden" name="embed" value="1">'
            f'<input type="hidden" name="metadata__source" value="{E(source)}">'
            f'<button class="{btn}" type="submit">Subscribe</button></form>')


def privacy_note(rel, *, extra_class="", sample=False):
    """Short note under the form: free, unsubscribe anytime, link to the privacy policy (and optionally a sample issue)."""
    cls = "fine" + (" " + extra_class if extra_class else "")
    more = f' and <a href="{rel}newsletter-sample.html">a sample issue</a>' if sample else ""
    return f'<p class="{cls}">Free. Unsubscribe anytime. See the <a href="{rel}privacy.html">privacy policy</a>{more}.</p>'
