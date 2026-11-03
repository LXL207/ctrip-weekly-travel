"""Synthetic structural fixtures, not actual travel advice."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("content_check", ROOT / "scripts/check_content.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)

class ContentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ctrip-structure-")
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def pack(self, count=6, title="结构测试", tags=None, place="测试地点"):
        tags = tags if tags is not None else ["甲", "乙", "丙", "丁", "戊"]
        (self.folder / "README.md").write_text("仅测试结构。", encoding="utf-8")
        (self.folder / "02_动态信息核验记录.md").write_text("无真实旅行信息。", encoding="utf-8")
        prompts = "\n".join(f"## 图片{i}｜测试\n\n```text\n结构测试。\n```\n" for i in range(1, count + 1))
        (self.folder / "01_图片生成提示词.md").write_text(prompts, encoding="utf-8")
        body = "结构测试，非旅行攻略。\n\n" + " ".join("#" + t for t in tags)
        publication = f"## 2. 标题\n\n{title}\n\n## 3. 发布描述\n\n{body}\n\n## 4. 拍摄地点\n\n{place}\n"
        (self.folder / "03_发布内容.md").write_text(publication, encoding="utf-8")
        return CHECK.check_pack(self.folder)

    def test_supported_counts(self):
        for count in (5, 6, 10):
            with self.subTest(count=count): self.assertTrue(self.pack(count=count)["ok"])

    def test_unsupported_counts(self):
        for count in (4, 11):
            with self.subTest(count=count): self.assertFalse(self.pack(count=count)["ok"])

    def test_single_title(self):
        self.assertFalse(self.pack(title="标题甲\n标题乙")["ok"])

    def test_five_unique_topics(self):
        for tags in (["甲", "乙", "丙", "丁"], ["甲", "乙", "丙", "丁", "丁"], ["甲", "乙", "丙", "丁", "戊", "己"]):
            with self.subTest(tags=tags): self.assertFalse(self.pack(tags=tags)["ok"])

    def test_location(self):
        self.assertFalse(self.pack(place="")["ok"])

    def test_missing_files(self):
        self.assertFalse(CHECK.check_pack(self.folder)["ok"])

if __name__ == "__main__": unittest.main()
