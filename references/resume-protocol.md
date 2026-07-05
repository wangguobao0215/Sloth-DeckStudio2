# 断点续跑协议（v2.4）

重新启动时，**优先读取 `pipeline-state.json`**，再检查磁盘上已有的中间产物。

## pipeline-state.json schema

```json
{
  "version": "2.4",
  "started_at": "ISO-8601",
  "stages": {
    "deep_scout": {"status": "completed|in_progress|failed", "completed_at": "ISO-8601"},
    "architect":  {"status": "completed|in_progress|failed", "completed_at": "ISO-8601"},
    "visual_director": {"status": "completed|in_progress|failed", "completed_at": "ISO-8601"},
    "slide_wright": {"status": "completed|in_progress|failed",
                     "completed_pages": [1,2,...,15],
                     "total_pages": 25,
                     "completed_at": null},
    "compass":    {"status": "completed|in_progress|failed", "score": 87, "grade": "B"}
  }
}
```

## 续跑逻辑

1. 如果 `pipeline-state.json` 存在，读取各 stage 的 status
2. `status=in_progress` 的 stage → 验证其产物完整性，不完整则重跑该 stage
3. `status=completed` 的 stage → 跳过
4. `status=failed` 或产物不存在 → 从该 stage 开始重跑
5. 每个 stage 完成后更新 `pipeline-state.json`

## 产物完整性检查

| 检查文件 | 存在且状态=completed → |
|---------|--------|
| 研究备忘录 | 跳过 DeepScout |
| Ghost Deck | 跳过 Architect |
| 视觉方案单 | 跳过 Visual Director |
| SVG 文件集（数量=total_pages） | 跳过 SlideWright |
| QC 报告 | 跳过 Compass |
