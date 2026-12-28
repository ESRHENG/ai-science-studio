# AI 科普短剧工作室 · AI Science Studio

**本版新增功能与《车轮》示例原创作者　Keane · [@esrhengwu](https://x.com/esrhengwu)**

给一个问题，得到一集能试读、能分镜、能交给剪辑师的科普短剧。支持即梦、可灵等工具的提示词编排。拍摄与视频生成由你选择的工具完成。

[直接读 Skill](SKILL.md)　·　[看完整剧本](examples/wheel/ep01/剧本.md)　·　[复制分镜和视频提示词](examples/wheel/ep01/提示词.md)　·　[查看剪辑表](examples/wheel/ep01/剪辑表.csv)

## 原版短剧预览

[![《睡觉真的比健身重要一万倍？》八格剧照，点击观看演示](assets/ep01-frames.jpg)](assets/demo.mp4)

[观看 90 秒演示](https://github.com/user-attachments/assets/53b091e5-3357-48dc-af7c-321efecba660)　·　[本仓库视频](assets/demo.mp4)　·　[查看原图](assets/ep01-frames.jpg)

剧照与视频来自硅基废话（[@DDJCXX](https://x.com/DDJCXX)）的 [AI Science Series](https://github.com/10291124jcjc-dotcom/ai-science-series/tree/519724cb10632e24e1e5e36a57f47c8ac7f3f403/assets)，按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 原样收录。

## 本版原创示例 · 车轮为什么会倒转？

> 阿禾皱着眉说「完了，客户说我装反了。」  
> 咔哒问「他看的是车，还是视频？」  
> 阿禾把手机贴在轮架旁。「现场往前，录像倒着走！」  
> 阿禾撕下一截橙色胶带。「那我给它做个记号。」

《车轮在往前转，录像里怎么倒着走？》用 45 秒讲一个拍摄错觉。三段分别用 12、18、15 秒，共 14 镜。第二段只听见角色对话，镜头留给轮子，避免角色意外出现在演示里。

下载项目后用浏览器打开 [试映.html](examples/wheel/ep01/试映.html)，点播放或拖动时间线，逐镜查看台词、画面、音效、字卡和证据编号。试映是无声文字预演，示例不含生成的视频。

## 把这一段发给 AI

```text
请读取 https://github.com/ESRHENG/ai-science-studio/blob/main/SKILL.md ，按 AI Science Studio 做一集「为什么手机拍到的车轮像在倒转？」。45 秒，9:16，开头直接出现矛盾，用两个原创角色和一个可拍的实验讲清原理。核对原文后再写数字，交付逐镜剧本、参考图顺序、视频提示词和字幕。不能运行脚本时直接给我文本。
```

可将题目换成自己的。只想看文字就把 [SKILL.md](SKILL.md) 内容粘进对话。想按系列持续制作，可将本仓库作为独立 Skill 安装，和原版并存。

### 安装到 Claude Code

```bash
git clone https://github.com/ESRHENG/ai-science-studio.git ~/.claude/skills/ai-science-studio
```

### 本地试跑

在仓库根目录运行。剧本、提示词、字幕、剪辑表和试映只用 Python 3.9+ 标准库，无需 API 密钥。图片拼格需要 Pillow，视频检查与拼接需要 FFmpeg 和 ffprobe。

```bash
python scripts/setup_check.py my-show ep01
python scripts/make_prompts.py my-show ep01 all --strict
```

第一次会复制可运行的车轮示例。换选题时，按 [字段说明](templates/fields.md) 重写系列设定和当集数据，换掉例子中的证据。初始化保留已有 JSON，重新导出会更新同名制作文件，手工改稿请先另存。

| 得到什么 | 怎么用 |
| --- | --- |
| [设定图提示词](examples/wheel/设定图提示词.md) | 固定角色外观与场景方向，供后续各集复用 |
| [剧本](examples/wheel/ep01/剧本.md) | 核对每镜起止点、台词、原始来源和演示假设 |
| [提示词](examples/wheel/ep01/提示词.md) | 按出镜角色、场景、分镜图顺序放参考图。生成工具的时长与素材上限请按当前界面调整 |
| [字幕](examples/wheel/ep01/字幕.srt) | 直接导入剪辑软件，按实际配音二次校时 |
| [剪辑表](examples/wheel/ep01/剪辑表.csv) | 按时间码安排拍摄、后期字卡和音效 |
| [离线试映](examples/wheel/ep01/试映.html) | 在生成视频前先听自己试读，定位说不完的句子 |

## 只改出错的镜头

```bash
python scripts/make_prompts.py my-show ep01 check --strict
python scripts/make_prompts.py my-show ep01 panel 5 --seg 2
python scripts/make_prompts.py my-show ep01 patch 4-4 --seg 2
```

示例第二段用六宫格。第 4 镜承接第 3 镜的推镜，因此补拍自动扩展为第 3–4 镜，替换该段第 6–12 秒。单格重绘会按实际行列给出分割方式。命令输出的是生成提示词和剪辑参数。

### 有了视频再做这一步

```bash
python scripts/review_clip.py my-show ep01
python scripts/compile.py concat my-show/ep01/成片.mp4 my-show/ep01/clips/第1段.mp4 my-show/ep01/clips/第2段.mp4 my-show/ep01/clips/第3段.mp4
python scripts/compile.py replace my-show/ep01/clips/第2段.mp4 6 12 补拍.mp4 修订第2段.mp4
```

切点检测不能判断画面是否正确。检查人物、屏幕内容、剪辑节奏和真实配音。演示数据、字幕和公式建议后期叠加。只使用已获授权的素材，按发布平台要求标注 AI 生成。

## 与原版的区别

- 可选现场破案、对照实验、赌约时间线和反事实推演。各段独立计时，旧的 seg_seconds 仍可读。
- 为每句关键台词关联证据，区分虚构情节与事实。严格模式检查出处字段、时长、参考图预算和前后段状态。脚本不会自动核实研究结论。
- 仅有画外音的角色不占全段参考图位。根据真实镜头格数生成单格修复指令，补拍保留连续运镜。
- 统一时间轴导出 SRT、CSV 和离线试映。媒体工具会保护已存在的输出视频，检查补拍片段是否过短，处理首尾替换。

运行 `python -m unittest discover -s tests -v` 做回归测试。没有 FFmpeg 时自动跳过媒体用例。

## 来源与许可

本版由 Keane（[@esrhengwu](https://x.com/esrhengwu)）改编和维护。上游为硅基废话（[@DDJCXX](https://x.com/DDJCXX)）的 [AI Science Series](https://github.com/10291124jcjc-dotcom/ai-science-series/tree/519724cb10632e24e1e5e36a57f47c8ac7f3f403)。保留其版权及许可声明。重新编写制作流程、样例和操作指南，扩展提示词与媒体工具，新增时间线、文字试映和自动测试。原版剧照与演示视频收录于 [assets](assets/)。

脚本和测试按 MIT 发布。文档、模板和范例按 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) 署名、非商业使用。详见 [LICENSE](LICENSE)。
