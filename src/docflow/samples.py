"""The bundled sample document, so the demo needs no setup."""

SAMPLE_PATH = "examples/sample_doc.md"

SAMPLE_DOC = """# 发布前检查清单（草案）

我们目前的发布流程依赖人工核对，容易漏项。目标是让流程可以被自动执行。

## 必须满足的要求

- [ ] 必须在发布前运行全部单元测试，失败时阻断发布
- [ ] 必须在发布前生成并归档构建产物
- [ ] 应该在变更日志中记录本次发布的版本号
- [ ] 需要把发布结果同步到内部通知频道

## 非目标

- 不负责灰度发布策略的选择
"""
