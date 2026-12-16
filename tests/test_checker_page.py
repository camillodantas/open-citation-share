import pathlib, unittest
PAGE=(pathlib.Path(__file__).parent.parent/"docs/index.html").read_text()
class CheckerPage(unittest.TestCase):
    def test_human_input(self):
        for s in ['id="news"','Check this news','Try a strong example','Try a weak example']:
            self.assertIn(s,PAGE)
    def test_visual_output(self):
        for s in ['Site E-E-A-T','Author E-E-A-T','Veracity Weight','Forgery Risk','Confidence','Unknown']:
            self.assertIn(s,PAGE)
    def test_honest_unknown_no_fetch(self):
        self.assertIn('not fetched',PAGE); self.assertIn('never',PAGE)
        self.assertNotIn('fetch(',PAGE); self.assertNotIn('localStorage',PAGE)
    def test_english(self):
        self.assertIn('<html lang="en">',PAGE)
    def test_advanced_json_kept(self):
        self.assertIn('Evidence JSON',PAGE); self.assertIn('eeat-weights/v1',PAGE)
    def test_rich_panel(self):
        for x in ['What this tool is for','How to read your result','Evidence checklist','Publishers']:
            self.assertIn(x,PAGE)
if __name__=="__main__": unittest.main()
