# 携程一周旅行攻略 · ctrip-weekly-travel

面向准备出行的读者，通过联网检索与事实核验，生成可执行的旅行图文攻略。默认国内优先，兼顾境外。

这是一个Agent Skill，不是携程官方产品；不包含账号、密钥或自动发布程序。

## 输出

1. **5—10张独立图片生成提示词**：每条可单独复制给ChatGPT生成包含中文的完整图片，不依赖前图。
2. **一个标题**：与目的地、适用时间、图片和正文一致。
3. **详细发布描述**：细化路线、交通、吃住和返程，使用适量表情，搭配恰好五个相关话题。
4. **一个拍摄地点**：与主画面和路线相匹配的地点标签。

## 核心做法

- 检索从调用当天起连续七日已公布的活动或旅行机会，不把预测当实时热榜。
- 优先读取官方当期资料，区分已核事实、第三方参考和建议行程。
- 路线交代入口、顺序、转场、用餐、必要住宿、行李与返程，不虚构亲测或价格。
- 境外额外核验适用证件、入境条件、当地时间和接送交通。
- 不在每页机械印AI字样，不把生成图冒充实拍；适用的生成内容声明仍须如实处理。
- 只制作文字与提示词，不自动生图、订房购票或发布。

## 安装

需要支持本地技能的Codex环境和可用于公开搜索、读取网页的工具。可选结构检查脚本需要Python 3.10+，无第三方Python依赖。

```sh
git clone https://github.com/LXL207/ctrip-weekly-travel.git "$HOME/.codex/skills/ctrip-weekly-travel"
```

若配置了CODEX_HOME，使用其skills目录。目标目录已存在时先检查，避免覆盖个人修改。让SKILL.md位于技能目录根部，在新对话中调用；也可让支持文件的助手直接读取SKILL.md后执行。

## 使用

```text
使用 $ctrip-weekly-travel 搜索未来七天值得安排的旅行机会，国内优先、境外兼顾，直接生成今天的第一篇攻略。
```

也可明确目的地、人群、日期和天数：

```text
使用 $ctrip-weekly-travel，为准备下周末到指定城市的游客制作两日攻略。先核开放、预约和交通，再交付独立图片提示词、一个标题、详细描述及五话题、一个地点。
```

## 结构

```text
SKILL.md                  技能入口
agents/openai.yaml        名称、描述与默认调用
references/research.md    联网、核验与路线
references/output.md      提示词和发布文案约定
references/project.md     可选项目接入
scripts/check_content.py  内容包结构检查
tests/test_content.py     结构检查回归测试
```

检查已保存的内容包：

```sh
python scripts/check_content.py /path/to/content-pack
python -m unittest discover -s tests -v
```

结构检查通过不代表旅游事实、实际图片或平台发布状态已验收；出行条件仍需按日期核实。本技能不承诺浏览量或推荐效果。

## 许可证

[MIT](LICENSE)。使用者需自行确认引用资料和第三方素材的使用权限；本许可证不授予第三方商标、素材或账号权限。
