"""Basic privacy and content checks for the public static website."""
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"


class PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = False
        self.h1 = 0
        self.forms = 0
        self.scripts = 0
        self.external_assets = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.title = True
        elif tag == "h1":
            self.h1 += 1
        elif tag == "form":
            self.forms += 1
        elif tag == "script":
            self.scripts += 1
        elif tag in ("script", "img", "iframe", "link") and attrs.get("src", "").startswith(("http://", "https://")):
            self.external_assets.append(attrs["src"])
        if tag == "a":
            self.links.append(attrs.get("href", ""))


def inspect(name):
    path = SITE / name
    assert path.is_file(), f"Missing public page: {name}"
    source = path.read_text(encoding="utf-8")
    parser = PageInspector()
    parser.feed(source)
    assert "<!doctype html>" in source.lower(), f"{name}: missing HTML doctype"
    assert parser.h1 == 1, f"{name}: expected one main heading"
    assert parser.forms == 0, f"{name}: public static pages must not collect form data"
    assert parser.scripts == 0, f"{name}: avoid unreviewed client-side scripts"
    assert not parser.external_assets, f"{name}: unexpected external assets: {parser.external_assets}"
    assert not any("localhost" in link or "127.0.0.1" in link for link in parser.links), f"{name}: local-only link leaked"


def main():
    inspect("index.html")
    inspect("privacy.html")
    landing = (SITE / "index.html").read_text(encoding="utf-8")
    privacy = (SITE / "privacy.html").read_text(encoding="utf-8")
    assert "hosted web edition in preparation" in landing.lower()
    assert "does not contain the Harry assistant chat service" in privacy
    assert "harishparlapati-design/AI-ASSITANYT" in landing
    print("Static website checks: OK")


if __name__ == "__main__":
    main()
