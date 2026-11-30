import importlib.util
from pathlib import Path
import tempfile
import unittest
spec=importlib.util.spec_from_file_location('search_core',Path(__file__).resolve().parents[1]/'packages/saffroncore-desktop/root/usr/share/saffroncore/search_core.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)

class Search(unittest.TestCase):
    def test_unicode_and_ranking(self):
        items=[{'title':'Café notes'},{'title':'Café'},{'title':'Other','detail':'cafe'}]
        self.assertEqual([x['title'] for x in s.rank(items,'cafe')],['Café','Café notes','Other'])
    def test_filename_scope_and_cancellation(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'Documents').mkdir();(root/'.private').mkdir()
            (root/'Documents/café.txt').write_text('Not indexed by content')
            (root/'.private/cafe.txt').write_text('private')
            (root/'Documents/link-cafe').symlink_to(root/'.private/cafe.txt')
            found,partial=s.find_files(root,'cafe')
            self.assertFalse(partial);self.assertEqual([x['title'] for x in found],['café.txt'])
            self.assertEqual(s.find_files(root,'indexed')[0],[])
            self.assertEqual(s.find_files(root,'cafe',lambda:True)[0],[])
            self.assertTrue(s.find_files(root,'cafe',budget=0)[1])
    def test_untrusted_web_output(self):
        data=b'<rss><channel><item><title>&lt;b&gt;Good&lt;/b&gt;</title><link>https://example.org/a</link><description>Summary</description></item><item><title>Bad</title><link>file:///etc/passwd</link></item><item><title>Bad</title><link>javascript:alert(1)</link></item></channel></rss>'
        result=s.parse_results(data);self.assertEqual(len(result),1);self.assertEqual(result[0]['title'],'Good')
        with self.assertRaises(ValueError):s.parse_results(b'<!DOCTYPE rss><rss/>')
        with self.assertRaises(ValueError):s.parse_results(b'<html>Blocked</html>')
        self.assertFalse(s.safe_web_url('https://user:secret@example.org'))
        self.assertFalse(s.safe_web_url('https://example.org/\nfoo'))
    def test_query_encoding(self):
        self.assertIn('q=a%26b',s.web_url('a&b'))

if __name__=='__main__':unittest.main()
