"""Seed defects into a good site and verify that the validation gate kills them."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

SPEC = importlib.util.spec_from_file_location('check_site', Path(__file__).resolve().parents[1] / 'scripts/check_site.py')
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


class SiteMutationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.html = '<h1 id="top">Page</h1><h2 id="detail">Detail</h2><a href="#detail">Read</a><img src="image.svg" alt="Diagram">'
        (self.root / 'index.html').write_text(self.html)
        (self.root / 'image.svg').write_text('<svg/>')
        self.assertEqual([], checker.check_site(self.root)['errors'])

    def assert_mutation_killed(self, old, new, error):
        (self.root / 'index.html').write_text(self.html.replace(old, new))
        self.assertTrue(any(error in message for message in checker.check_site(self.root)['errors']))

    def test_missing_anchor(self):
        self.assert_mutation_killed('href="#detail"', 'href="#deleted"', 'missing anchor')

    def test_missing_image(self):
        self.assert_mutation_killed('src="image.svg"', 'src="missing.svg"', 'missing target')

    def test_duplicate_ids(self):
        self.assert_mutation_killed('id="detail"', 'id="top"', 'duplicate id')

    def test_missing_alt(self):
        self.assert_mutation_killed(' alt="Diagram"', '', 'image missing alt')

    def test_heading_gap(self):
        self.assert_mutation_killed('<h2 ', '<h4 ', 'heading skips')

    def test_multiple_page_titles(self):
        self.assert_mutation_killed('<h2 ', '<h1 ', 'expected one h1')

    def test_missing_srcset_image(self):
        self.assert_mutation_killed('src="image.svg"', 'src="image.svg" srcset="missing.svg 2x"', 'missing target')

    def test_relative_feed_urls(self):
        feed = ET.fromstring('<rss xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
                             '<link>https://sirix.io/</link>'
                             '<atom:link href="https://sirix.io/feed.xml" rel="self"/>'
                             '<item><link>https://sirix.io/post.html</link>'
                             '<guid>https://sirix.io/post.html</guid></item></channel></rss>')
        path = self.root / 'feed.xml'
        path.write_text(ET.tostring(feed, encoding='unicode'))
        self.assertEqual([], checker.check_site(self.root)['errors'])
        for selector, attribute, error in (
            ('.//channel/link', None, 'link/guid'),
            ('.//item/link', None, 'link/guid'),
            ('.//guid', None, 'link/guid'),
            ('.//{http://www.w3.org/2005/Atom}link', 'href', 'self link'),
        ):
            with self.subTest(selector=selector):
                element = feed.find(selector)
                original = element.get(attribute) if attribute else element.text
                if attribute:
                    element.set(attribute, '/')
                else:
                    element.text = '/'
                path.write_text(ET.tostring(feed, encoding='unicode'))
                self.assertEqual([f'feed.xml: {error} must be an absolute HTTPS URL'],
                                 checker.check_site(self.root)['errors'])
                if attribute:
                    element.set(attribute, original)
                else:
                    element.text = original

    def test_valid_empty_feed(self):
        # RSS permits an empty channel; removing template posts must not break it.
        feed = '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>' \
               '<title>SirixDB</title><description>Project updates</description>' \
               '<link>https://sirix.io/</link>' \
               '<atom:link href="https://sirix.io/feed.xml" rel="self" type="application/rss+xml"/>' \
               '</channel></rss>'
        (self.root / 'feed.xml').write_text(feed)
        self.assertEqual([], checker.check_site(self.root)['errors'])
        self.assertEqual([], ET.fromstring(feed).findall('.//item'))

    def test_missing_css_asset(self):
        (self.root / 'main.css').write_text('body { background: url(missing.png); }')
        self.assertTrue(any('missing target' in error for error in checker.check_site(self.root)['errors']))

    def test_same_site_absolute_anchor_is_checked(self):
        self.assert_mutation_killed('href="#detail"', 'href="https://sirix.io/#deleted"', 'missing anchor')

    def test_encoded_relative_path(self):
        (self.root / 'with space.html').write_text('<h1 id="yes">Target</h1>')
        (self.root / 'index.html').write_text(self.html + '<a href="with%20space.html#yes">Encoded</a>')
        self.assertEqual([], checker.check_site(self.root)['errors'])


QUICKSTART = ('<div class="qs"><ol>'
              '<li><pre><span class="qs-cmd"><span class="qs-l">docker run --rm img\n</span></span></pre></li>'
              '<li><pre><span class="qs-cmd"><span class="qs-l"><span class="k">curl</span> -X PUT a \\\n</span>'
              '<span class="qs-l">  -d \'{}\'\n</span></span><span class="qs-out">{"a":1}\n</span></pre></li>'
              '</ol></div>')
HEAD = '<head><meta name="description" content="{}"></head>'
JSON_LD = ('<script type="application/ld+json">{"@type": "SoftwareApplication", "name": "SirixDB", '
           '"applicationCategory": "DatabaseApplication", '
           '"license": "https://opensource.org/licenses/BSD-3-Clause", '
           '"offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}</script>')


class FirstContactMutationTests(unittest.TestCase):
    """Seed defects into a minimal first-contact site and verify each is reported."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name) / 'site'
        (self.root / 'docs').mkdir(parents=True)
        self.files = {
            'index.html': HEAD.format('Home') + JSON_LD +
                          '<section class="lp-hero"><h1>Every change kept.</h1><p>Open-source bitemporal database</p></section>'
                          '<section class="band" id="start">' + QUICKSTART + '</section><section id="later"></section>',
            'docs/getting-started.html': HEAD.format('Start in a minute') + QUICKSTART,
            'docs/rest-api.html': HEAD.format('REST reference'),
            'sitemap.xml': '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                           '<url><loc>https://sirix.io/</loc></url>'
                           '<url><loc>https://sirix.io/docs/getting-started.html</loc></url>'
                           '<url><loc>https://sirix.io/docs/rest-api.html</loc></url></urlset>',
            'robots.txt': 'User-agent: *\nAllow: /\n\nSitemap: https://sirix.io/sitemap.xml\n',
        }
        self.write()
        self.assertEqual([], checker.check_first_contact(self.root))

    def write(self):
        for name, text in self.files.items():
            (self.root / name).write_text(text)

    def assert_mutation_killed(self, name, old, new, error):
        self.assertIn(old, self.files[name])
        self.files[name] = self.files[name].replace(old, new)
        self.write()
        errors = checker.check_first_contact(self.root)
        self.assertTrue(any(error in message for message in errors), errors)

    def test_extracts_commands_without_output(self):
        steps, problem = checker.quickstart_steps(self.files['index.html'])
        self.assertIsNone(problem)
        self.assertEqual([[('qs-cmd', 'docker run --rm img')],
                          [('qs-cmd', "curl -X PUT a \\\n  -d '{}'"), ('qs-out', '{"a":1}')]], steps)

    def test_a_nested_list_in_a_step_does_not_truncate_the_quick_start(self):
        nested = QUICKSTART.replace('<li><pre>', '<li><ol><li>read this first</li></ol><pre>', 1)
        steps, problem = checker.quickstart_steps(nested)
        self.assertIsNone(problem)
        self.assertEqual([[('qs-cmd', 'docker run --rm img')],
                          [('qs-cmd', "curl -X PUT a \\\n  -d '{}'"), ('qs-out', '{"a":1}')]], steps)

    def test_first_screen_without_database(self):
        self.assert_mutation_killed('index.html', 'bitemporal database', 'bitemporal analytics', 'never says "database"')

    def test_database_below_first_screen_does_not_count(self):
        self.files['index.html'] = self.files['index.html'].replace('</section><section id="later">',
                                                                      '<p>database</p></section><section id="later">')
        self.assert_mutation_killed('index.html', 'bitemporal database', 'bitemporal analytics', 'never says "database"')

    def test_start_not_after_first_screen(self):
        self.assert_mutation_killed('index.html', '<section class="band" id="start">',
                                    '<section id="video"></section><section class="band" id="start">', '#start must be')

    def test_quickstart_block_missing(self):
        self.assert_mutation_killed('index.html', '<div class="qs">', '<div>',
                                    'quick start (div.qs) not found')

    def test_quickstart_block_unterminated(self):
        self.assert_mutation_killed('index.html', '</ol></div>', '</ol>',
                                    'quick start (div.qs) publishes no complete step list')

    def test_pages_publish_different_commands(self):
        self.assert_mutation_killed('docs/getting-started.html', 'docker run --rm img', 'docker run img', 'differs between')

    def test_page_missing_from_sitemap(self):
        self.assert_mutation_killed('sitemap.xml', '<url><loc>https://sirix.io/docs/rest-api.html</loc></url>', '',
                                    'docs/rest-api.html is not listed')

    def test_sitemap_lists_missing_page(self):
        self.assert_mutation_killed('sitemap.xml', 'docs/rest-api.html</loc>', 'docs/rest.html</loc>', '(404)')

    def test_robots_without_sitemap(self):
        self.assert_mutation_killed('robots.txt', 'Sitemap: https://sirix.io/sitemap.xml', '',
                                    'missing "Sitemap: https://sirix.io/sitemap.xml"')

    def test_robots_missing(self):
        (self.root / 'robots.txt').unlink()
        self.assertIn('robots.txt: missing', checker.check_first_contact(self.root))

    def test_homepage_missing(self):
        (self.root / 'index.html').unlink()
        self.assertIn('index.html: missing', checker.check_first_contact(self.root))

    def test_docs_page_reuses_description(self):
        self.assert_mutation_killed('docs/rest-api.html', 'REST reference', 'Start in a minute', 'not its own')

    def test_docs_page_without_description(self):
        self.assert_mutation_killed('docs/rest-api.html', HEAD.format('REST reference'), '<head></head>',
                                    'missing meta description')

    def test_json_ld_does_not_parse(self):
        self.assert_mutation_killed('index.html', 'ld+json">{', 'ld+json">{,', 'does not parse')

    def test_json_ld_wrong_application_category(self):
        self.assert_mutation_killed('index.html', '"DatabaseApplication"', '"WebApplication"',
                                    "applicationCategory is 'WebApplication', not 'DatabaseApplication'")

    def test_json_ld_wrong_license(self):
        self.assert_mutation_killed('index.html', 'https://opensource.org/licenses/BSD-3-Clause',
                                    'https://opensource.org/licenses/MIT',
                                    "license is 'https://opensource.org/licenses/MIT'")

    def test_json_ld_without_free_offer(self):
        self.assert_mutation_killed('index.html',
                                    ', "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}', '',
                                    "offers.price is None, not '0'")

    def test_json_ld_missing(self):
        self.assert_mutation_killed('index.html', JSON_LD, '', 'JSON-LD for SirixDB missing')


if __name__ == '__main__':
    unittest.main()
