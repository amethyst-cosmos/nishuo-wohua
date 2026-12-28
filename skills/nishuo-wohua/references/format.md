# 单文件故事地图的组装

以下为可选组件的接口说明，作品的画风、构图与交互设计不受该组件约束。可按用户需要自由制作。

脚本只负责排版、词表、局部放大、选站、点读、暂停、遮词复习和重试。由创作者为每批输入编写故事、绘图和动作。可先把以下最小数据跑通，再按需要增加站点。图像和动作层与 JSON 同目录。

```json
{
  "title":"纸船的旅行",
  "intro":"小船为什么在瀑布前停了下来？点图上的词去找答案。",
  "alt":"一只纸船漂在水面，铁锚在水下。",
  "credit":"原创分镜 · 河流篇",
  "art":"river.svg",
  "size":[1200,800],
  "layer":"actions.svg",
  "targets":["float","sink"],
  "lang":"en-US",
  "stops":[{
    "name":"小船停住了",
    "tag":"相反动作",
    "story":"纸船浮在水面，小锚却沉到了河底，把船拉住了。",
    "at":[580,680],
    "focus":[600,410,860],
    "words":[
      ["float","漂浮","Paper boats float on water.","纸船浮在水面上。"],
      ["sink","下沉","Iron anchors sink in water.","铁锚在水里会下沉。"]
    ],
    "cue":"小船和铁锚在水中分别做了什么？说出两个动词。",
    "note":"想象水面这条线。纸船留在线上，小锚从线上往下走。"
  }]
}
```

- art 是本地 PNG、JPEG、WebP 或无脚本、自包含的静态 SVG。size 是原图宽高，使用同一坐标系。图片不依赖网络字体或远程资源。
- targets 按用户原词列全，构建会报告主词条漏项。本组件内每站 words 为 1–3 项，每项四个字符串。单独引入的新词可以放在该站可选的 `"extra":[["anchor","锚"]]`，只在详情和索引显示。选配 lang 决定本地语音。credit 和 tag 可省略。例句短，译文自然。情节、标题、标签和回忆提示不要包含要猜的原词。
- at 是整组词签的中心，建议留足两侧，按标签内容估计宽度，目标距画布边界至少 1%。默认尖角向上，用 `"above":true` 向下。长词可用 `"scale":0.92` 微调，优先移动词签或拆站。focus 是详情特写的中心点和取景宽度，画幅约 2.6:1，务必让局部也看得懂。站的数组顺序就是故事顺序。桌面可左右键翻页，手机先显示编号，放大后显示词签。
- layer 是可选的本地 SVG 片段文件。需要动效时为各站绘制可见动作，覆盖在底图的同一坐标上。以单个无命名空间的 g 为根，允许 path、rect、circle、ellipse、line、polygon、polyline、text、tspan、defs、渐变、mask、clipPath、animate、animateTransform、animateMotion 等。paint 引用仅用本地 url(#id)。不放 JS、事件属性、样式表、外部链接、声明或 DOCTYPE。文字答案写在词签上，动效里不要写英文答案。例子如下，坐标需对照画面修改。

```xml
<g>
  <g transform="translate(600 330)">
    <g stroke="#133d4c" stroke-width="7" fill="none" stroke-linecap="round">
      <path d="M0 -25V25 M-20 7Q0 42 20 7 M-12 -8H12"/>
      <circle cy="-30" r="5"/>
      <animateTransform attributeName="transform" type="translate" values="0 0;0 145;0 145;0 0" keyTimes="0;.45;.85;1" dur="5s" repeatCount="indefinite"/>
    </g>
  </g>
</g>
```

- 动画的静止帧也要有含义。已包含暂停、系统减少动态效果和会话内复习，不写入用户进度。若临时无法生成图片，亲绘连贯的 SVG 场景并用独立动作层，别把别批词表硬套进现成的地图。
- 构建后实测词签的边界与相交情况。调整数据和动作层后重新输出，不直接改生成文件中的大段图像数据。
