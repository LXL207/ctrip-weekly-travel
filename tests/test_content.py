"""Synthetic fixtures for the travel pack structure checker."""

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("content_check", ROOT / "scripts/check_content.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)

SAMPLE_BODY = (
    "这份文案只用于结构回归测试，下面的甲区和乙区都是虚构地点。"
    "如果要对照两天的安排，可以先确定两处主要看点，再把午饭放在转场前。"
    "文案需要写清上午和下午的安排，让读者一眼看懂哪一段需要提前确认。"
    "地图上的箭头只表示阅读顺序，画出线路之前应当查询真实地点的相对位置。"
    "\n\n"
    "第一天安排同一个片区的两处看点，第二天用剩余时间补上一段散步路线。"
    "住宿说明可以用回程是否方便和晚饭选择来组织，票务说明可以给出查询入口名称。"
    "如果发现临时调整，只留下会影响当天出行选择的信息。"
    "只在内部记录中保存来源和核验日期，读者看到的文字保持简明。"
    "这一段用来覆盖正常的文案长度，不对应任何真实车次、门票或营业时间。"
)


class ContentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ctrip-structure-")
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def pack(self, count=6, title="甲区乙区两天顺路游玩结构测试", tags=None,
             place="测试地点", description=SAMPLE_BODY, first_prompt=None):
        tags = tags if tags is not None else ["甲", "乙", "丙", "丁", "戊"]
        (self.folder / "README.md").write_text("仅测试结构。", encoding="utf-8")
        (self.folder / "02_动态信息核验记录.md").write_text(
            "测试链接 https://example.com/source", encoding="utf-8"
        )
        prompts = []
        for page in range(1, count + 1):
            prompt = f"生成第{page}页。竖版3:4手绘旅行信息示意。"
            if page == 1 and first_prompt is not None:
                prompt = first_prompt
            prompts.append(f"## 图片{page}｜测试\n\n```text\n{prompt}\n```\n")
        (self.folder / "01_图片生成提示词.md").write_text(
            "\n".join(prompts), encoding="utf-8"
        )
        body = description + "\n\n" + " ".join("#" + tag for tag in tags)
        publication = (
            f"## 2. 标题\n\n{title}\n\n"
            f"## 3. 发布描述\n\n{body}\n\n"
            f"## 4. 拍摄地点\n\n{place}\n"
        )
        (self.folder / "03_发布内容.md").write_text(publication, encoding="utf-8")
        return CHECK.check_pack(self.folder)

    def test_supported_counts(self):
        for count in (5, 6, 10):
            with self.subTest(count=count):
                result = self.pack(count=count)
                self.assertTrue(result["ok"])
                self.assertEqual(result["warnings"], [])
                self.assertTrue(250 <= result["description_chars"] <= 550)

    def test_unsupported_counts(self):
        for count in (4, 11):
            with self.subTest(count=count):
                self.assertFalse(self.pack(count=count)["ok"])

    def test_single_title(self):
        self.assertFalse(self.pack(title="标题甲\n标题乙")["ok"])

    def test_five_unique_topics(self):
        for tags in (["甲", "乙", "丙", "丁"], ["甲", "乙", "丙", "丁", "丁"],
                     ["甲", "乙", "丙", "丁", "戊", "己"]):
            with self.subTest(tags=tags):
                self.assertFalse(self.pack(tags=tags)["ok"])

    def test_location(self):
        self.assertFalse(self.pack(place="")["ok"])

    def test_missing_files(self):
        self.assertFalse(CHECK.check_pack(self.folder)["ok"])

    def test_page_instruction_matches_heading(self):
        for prompt in ("遗漏页码。", "生成第2页。竖版3:4。"):
            with self.subTest(prompt=prompt):
                result = self.pack(first_prompt=prompt)
                self.assertFalse(result["ok"])
                self.assertTrue(any("生成第1页。" in error for error in result["errors"]))

    def test_public_description_rejects_links(self):
        for link in ("https://example.com/source", "[查询说明](https://example.com/source)"):
            with self.subTest(link=link):
                result = self.pack(description=SAMPLE_BODY + "\n\n" + link)
                self.assertFalse(result["ok"])
                self.assertTrue(any("URL" in error for error in result["errors"]))

    def test_prompt_warnings_for_pixel_sizes_and_previous_page(self):
        result = self.pack(first_prompt="生成第1页。标题约62像素，风格同前图。")
        self.assertTrue(result["ok"])
        self.assertTrue(any("像素" in warning for warning in result["warnings"]))
        self.assertTrue(any("前图依赖" in warning for warning in result["warnings"]))

    def test_verbose_public_caveat_is_flagged(self):
        result = self.pack(description=SAMPLE_BODY + "轻装成人。")
        self.assertTrue(result["ok"])
        self.assertTrue(any("防杠" in warning for warning in result["warnings"]))


if __name__ == "__main__":
    unittest.main()
