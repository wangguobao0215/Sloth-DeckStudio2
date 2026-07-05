**deck_stage.js 浏览器演讲引擎（v3.2.0 新增）：**

可选的增强预览组件，将 preview.html 升级为可演讲的浏览器演示：

```html
<script src="deck_stage.js"></script>
<deck-stage width="1280" height="720">
  <section><!-- Slide 1 SVG --></section>
  <section><!-- Slide 2 SVG --></section>
  ...
</deck-stage>
```

**功能：**
- 固定尺寸 canvas（1280×720）+ auto-scale + letterbox
- 键盘导航：←/→/Space/Home/End/Esc
- 左右点击区域导航
- Slide counter（当前/总数）
- Speaker notes postMessage（支持外层渲染）
- Hash 导航：#slide-5 跳到第 5 张
- Print-to-PDF：Cmd+P / Ctrl+P 一页一 slide
- 自动 data-screen-label 标注

**使用场景：** 用户需要在浏览器中直接演讲，而非下载 PPTX。作为 PPTX 的降级/补充方案。
