# 输入与检查规则

示例使用 [series.json](series.json) 和 [episode.json](episode.json)。复制模板后先替换内容，再开始新选题。建议一集一个目录，素材路径从系列根目录开始写。

| 位置 | 字段 | 规则 |
| --- | --- | --- |
| series | ratio、style、lang_note | 成片画幅、美术摄影方向、语言和口型要求。可另填 sheet_style 与 scene_style |
| characters[] | id、name、ref、look、voice | ID 唯一。ref 是待准备的图片路径，脚本不检查图片是否已经生成。short、expressions、poses 可选 |
| scenes[] | name、look、ref、views | place 与 name 一致时才关联参考图。临时场景可省略 ref。单集同名场景优先 |
| episode | title、segments、facts | 可选 topic、challenge、bet、hooks、next_bet。建议写入已确定的结论和剧情 |
| facts[] | id、claim、source、url、note、checked | 一条证据对应一个 ID。链接应指向原文，note 写边界与定位。核查后才标 true |
| segments[] | title、seconds、shots | seconds 覆盖全局 seg_seconds，缺省 30 秒。单段 1–30 秒，精确到毫秒，镜数支持 1、2、3、4、5、6、8、9、10、12 |
| segments[] | entry、exit、cut、continuity | 同一动作跨段时，下一段 entry 与上一段 exit 填同一句。刻意跳切填写 cut 原因。continuity 为字符串数组 |
| shots[] | dur、place、cast、desc | 单镜至少 1 秒。cast 只列画面中可见的角色 ID。panel 可提供独立的静帧构图 |
| shots[] | link、card、sfx | link 描述从前一镜延续的运动，首镜不能填。card 留给后期，sfx 写现场声音 |
| lines[] | who、text、vo、claim、facts | 一句一人。画外音写 vo=true。事实句写 claim=true 并填写对应 facts 数组，例如 ["F1","F2"]。仅虚构情节里的数字可标 fiction=true |

```json
{
  "dur": 3,
  "place": "修车铺",
  "cast": [],
  "desc": "两帧轮圈叠放，突出顶部的角度差",
  "lines": [
    {"who": "guide", "text": "看着就像倒退了三度。", "vo": true, "claim": true, "facts": ["F2"]}
  ],
  "card": "27° − 30° = −3°"
}
```

普通模式会标注证据、数字和语速提醒。严格模式会在写文件前阻止带提醒的导出。非法时长、未知角色、跨段连续镜头、断开的末帧状态和越界补拍始终报错。默认参考图预算为 9 张，包含分镜图，可用 JIMENG_MAX_REFS 调整。

语速按每秒 6 个非标点字符估计，适用于普通话初筛。数字读法、英文缩写、重音和留白需试读。脚本不访问链接，无法辨别伪造来源、漏标的事实、文献质量或数字是否被曲解。
