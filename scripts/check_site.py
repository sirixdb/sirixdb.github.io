#!/usr/bin/env python3
"""Check a built Jekyll site without third-party dependencies.

External checks are optional: network errors, rate limits and bot challenges are
reported as unresolved, never silently counted as passing links.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urldefrag, urljoin, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.source = source
        self.ids = set()
        self.links = []
        self.errors = []
        self.headings = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        identity = attrs.get('id') or (attrs.get('name') if tag == 'a' else None)
        if identity:
            if identity in self.ids:
                self.errors.append(f'{self.source}: duplicate id {identity}')
            self.ids.add(identity)
        if tag == 'img' and 'alt' not in attrs:
            self.errors.append(f'{self.source}: image missing alt')
        if re.fullmatch(r'h[1-6]', tag):
            level = int(tag[1])
            if self.headings and level > self.headings[-1] + 1:
                self.errors.append(f'{self.source}: heading skips h{self.headings[-1]} to {tag}')
            self.headings.append(level)
        if tag == 'link' and set(attrs.get('rel', '').split()) & {'preconnect', 'dns-prefetch'}:
            return
        for key in ('href', 'src', 'poster'):
            if attrs.get(key):
                self.links.append(attrs[key])
        if attrs.get('srcset') and not attrs['srcset'].startswith('data:'):
            self.links.extend(item.strip().split()[0] for item in attrs['srcset'].split(',') if item.strip())


def check_site(root):
    root = Path(root).resolve()
    pages = {}
    errors = []
    external = set()
    for path in sorted(root.rglob('*.html')):
        key = path.relative_to(root).as_posix()
        page = Page(key)
        page.feed(path.read_text(encoding='utf-8'))
        pages[key] = page
        errors.extend(page.errors)
        if page.headings.count(1) != 1:
            errors.append(f'{key}: expected one h1, found {page.headings.count(1)}')
    references = [(name, link) for name, page in pages.items() for link in page.links]
    for path in root.rglob('*.css'):
        references.extend((path.relative_to(root).as_posix(), ref) for ref in
                          re.findall(r'url\([\s\'"]*([^\s)\'"]+)', path.read_text(encoding='utf-8')))
    for source, ref in references:
        parsed = urlsplit(ref)
        if parsed.scheme in ('mailto', 'tel', 'data', 'javascript'):
            continue
        if parsed.netloc and parsed.hostname not in ('sirix.io', 'www.sirix.io'):
            if parsed.scheme in ('http', 'https', ''):
                external.add(urldefrag(ref if parsed.scheme else 'https:' + ref)[0])
            continue
        target = urlsplit(urljoin('https://sirix.io/' + source, ref))
        relative = unquote(target.path).lstrip('/')
        path = root / relative
        if path.is_dir():
            path = path / 'index.html'
        if not path.is_file():
            errors.append(f'{source}: missing target {ref}')
            continue
        fragment = unquote(target.fragment)
        key = path.relative_to(root).as_posix()
        if fragment and key in pages and fragment not in pages[key].ids:
            errors.append(f'{source}: missing anchor {ref}')
    feed = root / 'feed.xml'
    if feed.exists():
        try:
            tree = ET.parse(feed)
            for element in tree.findall('.//link') + tree.findall('.//guid'):
                if urlsplit(element.text or '').scheme != 'https':
                    errors.append('feed.xml: link/guid must be an absolute HTTPS URL')
            atom = tree.find('.//{http://www.w3.org/2005/Atom}link')
            if atom is None or urlsplit(atom.attrib.get('href', '')).scheme != 'https':
                errors.append('feed.xml: self link must be an absolute HTTPS URL')
        except ET.ParseError as error:
            errors.append(f'feed.xml: malformed XML: {error}')
    return {'pages': len(pages), 'references': len(references),
            'errors': sorted(set(errors)), 'external_urls': sorted(external)}


SITEMAP_NS = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
# Built pages that deployment replaces: the /dashboard/ placeholder is overwritten by the
# benchmark dashboard from sirixdb/sirix (see .github/workflows/jekyll.yml).
SITEMAP_EXEMPT = {'dashboard/index.html'}
QUICKSTART_PAGES = ('index.html', 'docs/getting-started.html')
REQUIRED_JSON_LD = {'applicationCategory': 'DatabaseApplication',
                    'license': 'https://opensource.org/licenses/BSD-3-Clause',
                    'offers.price': '0'}


class Quickstart(HTMLParser):
    """Collect the commands (.qs-cmd) and outputs (.qs-out) each step of div.qs publishes."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.steps = []
        self.spans = []
        self.item = None
        self.depth = 0
        self.seen = False

    def handle_starttag(self, tag, attrs):
        classes = (dict(attrs).get('class') or '').split()
        if tag == 'div':
            if self.depth or 'qs' in classes:
                self.depth += 1
                self.seen = True
            return
        if not self.depth:
            return
        if tag == 'pre':
            self.steps.append([])
        elif tag == 'span':
            kind = next((c for c in classes if c in ('qs-cmd', 'qs-out')), None)
            if kind and self.item is None and self.steps:
                self.item = [kind, '']
                self.steps[-1].append(self.item)
                self.spans.append(kind)
            else:
                self.spans.append(None)

    def handle_endtag(self, tag):
        if tag == 'div':
            self.depth = max(self.depth - 1, 0)
        elif self.depth and tag == 'span' and self.spans and self.spans.pop() is not None:
            self.item[1] = self.item[1].removesuffix('\n')
            self.item = None

    def handle_data(self, data):
        if self.item is not None:
            self.item[1] += data


def quickstart_steps(html):
    """Return (steps, problem): [[(kind, text), ...] per step] of div.qs, or why there are none."""
    parser = Quickstart()
    parser.feed(html)
    parser.close()
    steps = [[tuple(item) for item in step] for step in parser.steps if step]
    if not parser.seen:
        return [], 'quick start (div.qs) not found'
    if parser.depth or not steps:
        return [], 'quick start (div.qs) publishes no complete step list'
    return steps, None


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ('script', 'style', 'svg')

    def handle_endtag(self, tag):
        self.skip -= tag in ('script', 'style', 'svg') and self.skip > 0

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def text_of(html):
    parser = Text()
    parser.feed(html)
    return ' '.join(' '.join(parser.parts).split())


def meta_description(html):
    match = re.search(r'<meta name="description" content="([^"]*)"', html)
    return match.group(1).strip() if match else ''


def check_first_contact(root):
    """Checks for what a first-time visitor and a crawler need from the built site."""
    root = Path(root).resolve()
    errors = []
    homepage = root / 'index.html'
    if not homepage.exists():
        errors.append('index.html: missing')
    else:
        home = homepage.read_text(encoding='utf-8')
        sections = list(re.finditer(r'<section\b[^>]*>', home))
        hero = next((i for i, m in enumerate(sections) if 'lp-hero' in m.group(0)), None)
        if hero is None:
            errors.append('index.html: first screen (section.lp-hero) not found')
        else:
            end = sections[hero + 1].start() if hero + 1 < len(sections) else len(home)
            if not re.search(r'\bdatabase\b', text_of(home[sections[hero].start():end]), re.I):
                errors.append('index.html: the first screen never says "database"')
            if hero + 1 >= len(sections) or 'id="start"' not in sections[hero + 1].group(0):
                errors.append('index.html: #start must be the section right after the first screen')

    published = {}
    for page in QUICKSTART_PAGES:
        path = root / page
        steps, problem = quickstart_steps(path.read_text(encoding='utf-8')) if path.exists() else ([], 'missing')
        if problem:
            errors.append(f'{page}: {problem}')
        published[page] = steps
    if len({json.dumps(steps) for steps in published.values()}) > 1:
        errors.append('quick start differs between ' + ' and '.join(QUICKSTART_PAGES))

    sitemap = root / 'sitemap.xml'
    if not sitemap.exists():
        errors.append('sitemap.xml: missing')
    else:
        try:
            listed = set()
            for loc in ET.parse(sitemap).iter(SITEMAP_NS + 'loc'):
                url = urlsplit((loc.text or '').strip())
                relative = unquote(url.path).lstrip('/')
                target = root / relative
                if target.is_dir() or not relative:
                    target = target / 'index.html'
                if url.scheme != 'https' or url.hostname != 'sirix.io':
                    errors.append(f'sitemap.xml: {loc.text} is not an absolute https://sirix.io URL')
                elif not target.is_file():
                    errors.append(f'sitemap.xml: {loc.text} does not exist (404)')
                else:
                    listed.add(target.relative_to(root).as_posix())
            for path in sorted(root.rglob('*.html')):
                key = path.relative_to(root).as_posix()
                if key not in listed and key not in SITEMAP_EXEMPT:
                    errors.append(f'sitemap.xml: page {key} is not listed')
        except ET.ParseError as error:
            errors.append(f'sitemap.xml: malformed XML: {error}')
    robots = root / 'robots.txt'
    if not robots.exists():
        errors.append('robots.txt: missing')
    elif 'Sitemap: https://sirix.io/sitemap.xml' not in robots.read_text(encoding='utf-8'):
        errors.append('robots.txt: missing "Sitemap: https://sirix.io/sitemap.xml"')

    descriptions = {path.relative_to(root).as_posix(): meta_description(path.read_text(encoding='utf-8'))
                    for path in sorted(root.rglob('*.html'))}
    for key, description in descriptions.items():
        if not key.startswith('docs/'):
            continue
        others = [other for other, text in descriptions.items() if other != key and text == description]
        if not description:
            errors.append(f'{key}: missing meta description')
        elif others:
            errors.append(f'{key}: description is not its own (same as {others[0]})')

    home_json_ld = {}
    for path in sorted(root.rglob('*.html')):
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>',
                                path.read_text(encoding='utf-8'), re.S):
            try:
                data = json.loads(block)
            except json.JSONDecodeError as error:
                errors.append(f'{path.relative_to(root).as_posix()}: JSON-LD does not parse: {error}')
                continue
            if path.name == 'index.html' and path.parent == root and isinstance(data, dict):
                home_json_ld = data
    if home_json_ld.get('@type') != 'SoftwareApplication' or home_json_ld.get('name') != 'SirixDB':
        errors.append('index.html: SoftwareApplication JSON-LD for SirixDB missing')
    else:
        offers = home_json_ld.get('offers')
        facts = {**home_json_ld, 'offers.price': offers.get('price') if isinstance(offers, dict) else None}
        for field, expected in REQUIRED_JSON_LD.items():
            if facts.get(field) != expected:
                errors.append(f'index.html: JSON-LD {field} is {facts.get(field)!r}, not {expected!r}')
    return sorted(set(errors))


def check_external(url):
    try:
        # GET avoids the many sites that reject HEAD while serving the page.
        request = Request(url, headers={'User-Agent': 'SirixWebsiteLinkCheck/1.0'})
        with urlopen(request, timeout=20) as response:
            return {'url': url, 'status': response.status, 'final_url': response.url}
    except HTTPError as error:
        return {'url': url, 'status': error.code, 'error': str(error)}
    except (URLError, TimeoutError, OSError) as error:
        return {'url': url, 'status': None, 'error': str(error)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--external', action='store_true')
    args = parser.parse_args()
    if not args.site.is_dir():
        parser.error('site must be an existing build directory')
    result = check_site(args.site)
    result['errors'] = sorted(set(result['errors']) | set(check_first_contact(args.site)))
    if args.external:
        with ThreadPoolExecutor(max_workers=8) as executor:
            result['external_results'] = list(executor.map(check_external, result['external_urls']))
    print(json.dumps(result, indent=2))
    external_failures = any(item['status'] is None or item['status'] >= 400
                            for item in result.get('external_results', []))
    return 1 if result['errors'] or external_failures else 0


if __name__ == '__main__':
    sys.exit(main())
