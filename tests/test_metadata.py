"""WorkBuddy Skill metadata offline validator."""
import unittest
from pathlib import Path
import yaml

class WorkBuddyMetadataTests(unittest.TestCase):
    def test_workbuddy_frontmatter(self):
        skill=Path(__file__).resolve().parents[1]/"SKILL.md"
        content=skill.read_text(encoding="utf-8-sig")
        self.assertTrue(content.startswith("---\n"))
        meta=yaml.safe_load(content.split("---\n",2)[1])
        for name in ("name","display_name","display_name_en","description","description_zh","description_en","version","author"):
            self.assertIsInstance(meta.get(name),str)
            self.assertTrue(meta[name].strip())
        self.assertRegex(meta["name"],r"^[a-z][a-z0-9-]*$")
        zh=meta.get("examples_zh",[])
        en=meta.get("examples_en",[])
        self.assertEqual(len(zh),len(en))
        self.assertLessEqual(len(zh),4)
        self.assertTrue(all(isinstance(x,str) and x.strip() for x in zh+en))
        self.assertEqual(meta["version"],"1.0.2")
        self.assertEqual(meta["name"],"aibot-global-stock-research")
        root = skill.parent
        for f in root.rglob("*"):
            self.assertTrue(f.relative_to(root).as_posix().isascii(), str(f))
        self.assertTrue((root/"templates/equity-deep-dive-report.md").is_file())
        self.assertTrue((root/"templates/market-micro-daily-report.md").is_file())

if __name__=="__main__": unittest.main()
