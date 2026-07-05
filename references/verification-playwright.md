**Playwright 截图验证（v3.2.0 新增）：**

在 Compass L3 视觉审查前，自动执行浏览器截图验证：

```bash
# 生成每页 PNG 截图
python assets/verify_screenshots.py \
  --slides-dir slides/ \
  --output-dir verification-screenshots/ \
  --width 1280 --height 720 \
  --check-overflow --check-images --check-text-truncation
```

**检查项：**
- **元素溢出检测**：文字/图形是否超出画布边界
- **图片加载失败**：`<image>` 标签引用的文件是否存在、是否可渲染
- **文字截断检测**：CJK 文本是否因容器过窄而被截断
- **对比度自动校验**：文字与背景的对比度是否 ≥ 4.5:1（WCAG AA）
- **最小字号检查**：正文字号是否 ≥ 12px，注释是否 ≥ 10px

**输出：** `screenshot-report.json`，含每页通过/失败状态 + 截图路径。

**失败处理：**
- 任何页面截图验证失败 → 标记为 Compass L3 "严重"问题
- 自动附加上述 PNG 截图供人工复核
