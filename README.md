# video-sticker-toolkit

一个给 AI Agent 用的技能包：把「本地视频 → 可投稿的表情包素材包」这件事，从产品边界、抽帧推荐算法，一直讲到 AnimeGANv2 画风、图上文字/波浪贴纸、导出合规和 Playwright 实测方法。

配套的实现是一个纯浏览器工具（视频不上传、本地解码、本地导出 zip），但本仓库只包含**技能本身**——也就是让 Agent 能独立复现、改造、测试这类工具的知识与脚本，不依赖具体项目代码。

## 包含内容

| 文件 | 作用 |
| --- | --- |
| `SKILL.md` | 技能主文档：产品边界、推荐与去重、抽帧策略、画风、文字/贴纸、导出合规、实测方法、迭代流程 |
| `references/platform-specs.md` | 微信/抖音表情包尺寸、体积、审核规则，导出目录约定，合规检查清单 |
| `references/algorithms.md` | 五维打分、dHash 去重、推荐聚类、文字布局的公式与阈值 |
| `scripts/smoke_test.py` | Playwright 端到端冒烟测试模板（导入 → 抽帧 → 推荐 → 风格 → 导出 → 断言） |
| `scripts/check_pack.py` | 解压导出 zip，检查尺寸、体积、透明底、目录结构是否合规 |

## 安装

把整个目录放进 Agent 的技能目录即可，例如：

```bash
git clone https://github.com/mikki-liumk/video-sticker-toolkit.git ~/.claude/skills/video-sticker-toolkit
# 或 Manus：cp -r video-sticker-toolkit ~/skills/
```

目录中必须保留 `SKILL.md`，其余 `references/`、`scripts/` 按需加载。

## 什么时候会触发

- 从零做「视频抽帧 → 表情包 / 表情包制作器」
- 优化抽帧推荐、去重、场景切分
- 接入 AnimeGANv2 / onnxruntime-web 做图片画风
- 图上文字、竖排大字、波浪贴纸、文字预设
- 排查导出尺寸不是正方形、体积超标、透明底、抠图误伤主体
- 用 Playwright 做这类纯前端视频工具的自动化测试

## 快速开始

```bash
pip install playwright pillow
python -m playwright install chromium   # 或使用系统 Chromium

# 端到端冒烟测试（需先启动本地 dev server）
python scripts/smoke_test.py --url http://localhost:3000 --video /tmp/photos.webm

# 检查导出的素材包
python scripts/check_pack.py wechat-sticker-pack-8.zip --platform wechat
```

脚本是模板，选择器与路径按实际项目调整；`SKILL.md` 里记录了经过实测的选择器与踩坑点。

## 关键结论（摘自 SKILL.md）

- 微信、抖音都**没有**表情包投稿 API，不要承诺"自动上传"；导出合规 zip，让用户在网页手动批量上传。
- 默认原图正方形，风格是可选项；"铅笔线稿"多半是抠图把浅色主体误伤，先查抠图再换滤镜。
- 推荐只是起点：张数是目标不是硬指标，画面差异不够时少推荐。
- 风格推理失败回退原图并记 warning，不让整包失败。

## 许可

Apache License 2.0，见 [LICENSE.txt](LICENSE.txt)。
