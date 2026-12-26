# asset-engine — 100 秒视觉广告（v3 · Agent POV + 原创配乐/音效）

> 人给素材库，agent 自己找、自己用、自己回收。
> **engine 加速资产，资产加速内容。**

1:40（100.0s）、1920×1080 (16:9)、30fps、H.264 + AAC 立体声。极客 / cyber 风格；左侧是 **agent 的视角**（检索、比对、取用、构建、入库），右上角是 **agent 自己执行的真实命令**。图书馆只作为 3D 空间背景，不再作为叙事隐喻。

> **GitHub（CN）**：[`asset-engine-ad-source-cn`](https://github.com/cooper-atelier/asset-engine-ad-source-cn)（视频 + 网页源码） · [`asset-engine-ad-web-cn`](https://github.com/cooper-atelier/asset-engine-ad-web-cn)（网页版部署） · 在线：[cooper-atelier.github.io/asset-engine-ad-web-cn](https://cooper-atelier.github.io/asset-engine-ad-web-cn/)

## 网页版（GitHub Pages-ready）

在线版：**https://cooper-atelier.github.io/asset-engine-ad-web-cn/**（`asset-engine-ad-web-cn` 仓库）。`site/` 是可直接发布的纯静态站点（**18.56 MB / 50 files**，构建产物，不需要服务器或构建步骤），把同一条 100s 影片做成了网页：

- **实时版（桌面）**：`site/index.html` + `player.js/css` 负责影院壳；`ad.html` 是原片（1920×1080），通过 iframe 按视口缩放，父页面用 `postMessage('film-seek')` 逐帧驱动，并用 100s AAC 配乐作为母钟与声音。画面是真正的 Three.js / WebGL + Canvas + CSS 实时渲染，不是视频；播放更新按 30fps 节流（父页 rAF 跑 60fps，写 `t`）。
- **视频版 fallback（手机 / 无 WebGL2 / 省流量 / `?mode=video`）**：自动使用 720p MP4（10.65 MB，H.264 + AAC，带 faststart）和同一套控制条；`?mode=live` 可强制实时版。桌面 WebGL 加载失败或 15s 超时也会自动切到 video。
- **控制**：播放 / 暂停、拖动进度、静音、全屏、播放结束后重播；键盘 `Space` / `K` 播放暂停，`M` 静音，`F` 全屏，`←` / `→` ±5s（焦点在进度条时为 5s 步进），`Home` / `End` 跳到首尾。画面点击可暂停 / 继续。
- **预播放页**：`web_src/hero.jpg` 从原片 14.0s 隐藏 UI 叠层后截取的干净 3D 图书馆画面（1920×1080）；片尾海报 `assets/poster.jpg` 用作 video poster 与社交分享图。
- **站点资源**：4 个字体子集化为 WOFF2（共 316 KB）；18 张影片用图压缩（3.98 MB）；keyframe 转 WebP（228 KB）；配乐 AAC 160k（1.99 MB）；hero 290 KB；poster 310 KB；vendor 712 KB。1080p 主视频不重复打包，站内只放 720p fallback。许可与署名文件随站点发布：`site/CREDITS.md`、`site/assets/fonts/OFL.txt`、`site/assets/library/CREDITS.md`。
- **网页 QA（Chrome headless + Range 服务器实测）**：实时版与视频版均通过播放 / 暂停 / seek 42.5s / 结束 / 重播验证；实时版画面内 HUD 与父页面时间码同步（seek 42.5s → `00:42:15`）；桌面默认 `data-mode=live`，390×844 移动端默认 `data-mode=video`；控制台 0 报错、0 失败请求。图标显示、移动端布局、字号层级均已截图复核（`build/web_qa/`）。

### 重新构建 / 本地预览 / 发布

```sh
# 字体子集工具（已装入 .venv）
uv pip install --python .venv/bin/python fonttools brotli

# 构建 site/（需 ffmpeg 与已渲染的 out/asset-engine_ad_1080p.mp4、build/audio/asset_engine_score.wav）
.venv/bin/python tools/build_site.py          # 完整构建（字体/图片/音频/720p fallback）
.venv/bin/python tools/build_site.py --quick  # 只重写页面代码（ad.html / main.js / player.*）

# 本地预览（Python 自带 http.server 不支持 Range，720p 拖动 seek 会失效，所以用这个）
.venv/bin/python tools/serve_site.py         # http://127.0.0.1:8080/

# 网页版部署在独立仓库 cooper-atelier/asset-engine-ad-web-cn（Pages: main / 根目录）
# 更新（不要在 site/ 里 git init：build_site.py 会重建 site/，.git 会丢）
DEPLOY="$(mktemp -d)/asset-engine-ad-web-cn"
git clone https://github.com/cooper-atelier/asset-engine-ad-web-cn.git "$DEPLOY"
rsync -a --delete --exclude=.git --exclude=README.md site/ "$DEPLOY"/
git -C "$DEPLOY" add -A
git -C "$DEPLOY" commit -m "Update asset-engine web ad (live + 720p fallback)"
git -C "$DEPLOY" push
```

首次创建（已完成）用 `gh repo create cooper-atelier/asset-engine-ad-web-cn --public`，推送后启用 Pages：`gh api --method POST repos/cooper-atelier/asset-engine-ad-web-cn/pages --input - <<<'{"source":{"branch":"main","path":"/"}}'`。上线 URL 为 `https://cooper-atelier.github.io/asset-engine-ad-web-cn/`。`og:url` / `og:image` / `canonical` 已指向该地址。源文件在 `web_src/` 与视频源码仓库 `asset-engine-ad-source-cn`，构建脚本为 `tools/build_site.py`，本地预览服务器为 `tools/serve_site.py`。

## 成片

| 文件 | 规格 / 用途 |
|---|---|
| `out/asset-engine_ad_1080p.mp4` | **主交付**：1920×1080、30fps、H.264 High、yuv420p / BT.709 limited、AAC 48kHz 立体声 192k、**1:40（100.000s）**、58.4 MB |
| `out/asset-engine_ad_1080p_share.mp4` | 分享压缩版：AAC 128k、32.4 MB |
| `out/asset-engine_ad_poster.jpg` | 片尾定帧海报（99.2s，1920×1080） |
| `build/audio/asset_engine_score.wav` | 原创配乐 + 音效母带（100.000s、48kHz、24-bit、−15.5 LUFS） |
| `build/audio/asset_engine_score_raw.wav` | 混音原始总线（32-bit PCM，母带前） |
| `build/audio/spectrogram.png` | 配乐结构 / 场景边界 QA 频谱图 |
| `build/qa_contact_sheet.jpg` | 44 帧全片抽检图 |
| `build/qa_boundaries.jpg` | 42 帧场景切换 / 关键交互边界抽检图 |
| `out/_archive_v1_library/` | v1（图书馆隐喻版，120s 无声）归档 |
| `out/_archive_v2_120s_visual/` | v2（Agent POV，120s 无声）成片 / 分享版 / 海报归档 |

## v3 修改要点（对应反馈）

1. **总时长压到 1:40（100.0s），40s–1:30 段明显加速。** 原 40–90s 覆盖搜索、构建、入库三大段，节奏拖沓；新版重排整条时间轴：

| 段落 | v2（120s） | v3（100s） | 变化 |
|---|---|---|---|
| 00 人怎么唤起操作 | 13.2s | 12.4s | −0.8s |
| 01 Handoff | 12.8s | 10.8s | −2.0s |
| 02 The Acceleration | 13.0s | 10.8s | −2.2s |
| 03 Search + Match | 17.0s | 13.5s | −3.5s |
| 04 Use + Build | 18.0s | 12.5s | −5.5s |
| 05 Deposit | 17.0s | 12.5s | −4.5s |
| 06 The Flywheel | 16.0s | 14.0s | −2.0s |
| 07 Closing | 13.0s | 13.5s | +0.5s |
| **合计** | **120.0s** | **100.0s** | **−20.0s** |

   - 搜索段：扫描由 2.9s 缩至 2.6s，聚焦 / 弹出 / 理由全部提前，命令与真图图板同步重排。
   - 构建段：5 层构建 3.7s 完成，保留轮扫与完成标签直到切镜，去掉完成后的静止等待。
   - 入库段：计数在 1.85s 内完成，`ae search` 紧接 import 后启动，二次命中与金句全部前移，去掉原来 6s 以上的停顿。
   - 转场、命令面板、文字入场动效、3D 相机路径（`src/library3d.js`）全部重定时到 100s。
   - Handoff 尾部（21–22.8s）原先接近静止：新增 4 个 intent chip 的呼吸高亮、stream 动态省略号与橙光脉动，既消除等待感也确保压缩版不触发定格检测。

2. **加入原创配乐 + 音效。** 由 `tools/make_audio.py` 从零合成（不依赖外部音频采样）：
   - 100 BPM，A 小调 → F → C → G 循环，品牌揭示处转到 C 大调收束；合成 pad、贝斯、16 分琶音、四拍底鼓、军鼓/拍手、hat，以及总线压缩 / 限幅与两遍 loudnorm。
   - 音效跟随画面事件：三段输入打字声与 agent 回执提示音、命令行轻敲、搜索扫描与锁定提示音、5 层构建逐层音高、计数 tick 与完成和弦、二次搜索命中、飞轮四节点脉冲、品牌揭示的 riser + 低频冲击 + C 大调钟声。
   - 成片音频实测：**−15.5 LUFS / LRA 3.1 LU / 真峰值 −1.4 dBFS**；无 >0.8s 的 −45dB 以下静音段。

3. **去掉右上角 `SEQ 0x/08`。** 删除 `#hud-tr` 元素、CSS 规则与 `SCENES` 的 label 字段；画面只保留左上品牌、左下能力标签、右下时间码和底部进度线。

## 8 段叙事（100s）

| 时间 | 段落 | 屏幕核心信息 |
|---|---|---|
| 0:00–0:12.4 | **00 人怎么唤起操作** | “对 Agent 说。” HUMAN→AGENT 三条指令（下载 asset-engine / 把素材文件录入 / 之后只输入工作内容），三条 agent 回执；人只负责给工具、给文件、说要做什么 |
| 0:12.4–0:23.2 | **01 Handoff** | “人不指挥素材。只给目标。” 人类任务卡：“做一支‘哥特大学’主题的短片”；agent POV 解析 `gothic · university · manuscript · print` 并自定 `search → match → checkout → build → deposit`；右上执行真实 `ae search` |
| 0:23.2–0:34.0 | **02 The Acceleration** | “engine 加速资产，资产加速内容。” 四卡 + 六节链 `GOAL → AGENT SEARCH → ENGINE → CONTENT → DEPOSIT → CORPUS +`；金句“engine 与 agent 越磨合，知识库越充实、资产越多——asset 被 engine 加速，内容也跟着加速。” |
| 0:34.0–0:47.5 | **03 Agent POV · Search + Match** | “agent 自己找，自己比，自己选。” 真实 `ae search --media --publishable --query "Caxton" --limit 3` → #93（score −48.00）；12 格真实素材、扫描线、聚焦 #93、`AGENT PICK`、元数据与匹配理由 |
| 0:47.5–1:00.0 | **04 Agent POV · Use + Build** | “取用，即带出处。然后开始构建。” 真实 `ae checkout 93 54 30 --to build/agent_07 --credits build/agent_07/CREDITS.md --link copy`；作者 / 许可自动入档；agent 用 #93 / #54 / #30 / 1292 古印 5 层构建 `output/gothic_keyframe.png` |
| 1:00.0–1:12.5 | **05 Agent POV · Deposit** | “产出，回到素材库。” 真实库副本上执行真实 `ae import`：`asset_id 32477`、sha256 `988c643be3a2…`；语料 `32,476 → 32,477`、tags `3,525 → 3,526`；随即 `ae search --query "gothic_keyframe"` 命中 #32477 |
| 1:12.5–1:26.5 | **06 The Flywheel** | “为什么越用越快？” 人不再指定素材 → agent 用自己知识检索 → engine 把可用资产交给它 → 用过的、做出来的都回流 → 越磨合越快；右侧 engine × agent 飞轮持续旋转，`ASSETS ACCELERATED → CONTENT ACCELERATED` |
| 1:26.5–1:40.0 | **07 Closing** | “给 agent 一个素材库。它自己找，自己用，自己回收。你只需要说：要做什么。” 品牌落版 `asset-engine` / 给 agent 的素材加速层 / repo / CTA / 图片许可注脚 |

## 真实操作与数据

全部命令、行、数字来自 2026-12-26 对 `/Users/dino/Documents/Tools/asset-engine` 的实测；原始记录保存于 `build/engine_demo/`。

- **基础统计**：`assets=32476`、`locations=62973`、`bytes=6572318343`、`tags=3525`、`works=190`、`relations=16625`、`fts_rows=32476`。
- **搜索**：`ae search --hero --curated --publishable --query "gothic" --limit 5` → 30 / 31 / 33 / 141 / 142；`ae search --media --publishable --query "Caxton" --limit 3` → #93，score −48.0004；`ae search --query "gothic_keyframe" --limit 3` → #32477。
- **checkout**：`ae checkout 93 54 30 --to build/engine_demo/checkout --credits …/CREDITS.md --link copy` → `checkout: 3`、`errors: []`（`build/engine_demo/checkout.json` + `checkout/CREDITS.md`）。
- **import（真实跑通，写在一份临时 `assets.db` 副本上）**：`output/gothic_keyframe.png` 导入临时 root `ad_demo` → `asset_id 32477`，sha256 `988c643be3a2ecfc43d64af5f8e6eb2d47110841a7143ed33e6e7b3403b9175f`；前后统计对比见 `stats_before_import.txt` / `stats_after_import.txt`。真实库本体未被修改。
- **新资产构成**：`output/gothic_keyframe.png`（1600×900）由 `tools/make_keyframe.py` 用 #93 Caxton 画、#54 巴黎博士集会、#30 哥特建筑版画与 1292 巴黎大学古印合成；在 04 段逐层揭示、05 段入库。
- **候选图板**：12 个单元格全部是真实引擎资产（#93 / #62 / #54 / #60 / #65 / #66 / #64 / #116 / #30 / #33 / #58 / #83），出处与许可见 `CREDITS.md` 与 `assets/library/CREDITS.md`。

## 工程结构

```text
engine-广告/
├─ out/
│  ├─ asset-engine_ad_1080p.mp4          主成片（100s，带配乐/音效）
│  ├─ asset-engine_ad_1080p_share.mp4    分享压缩版
│  ├─ asset-engine_ad_poster.jpg         片尾海报（99.2s）
│  ├─ _archive_v1_library/               v1（图书馆隐喻版）归档
│  └─ _archive_v2_120s_visual/           v2（120s 无声版）归档
├─ output/
│  └─ gothic_keyframe.png                agent 构建的新素材（1600×900）
├─ src/
│  ├─ index.html                         8 个场景 DOM / 文案（无右上 SEQ）
│  ├─ style.css                          cyber HUD / 面板 / 动效样式
│  ├─ main.js                            确定性 seek(t)（0–100s）、command feed、动效
│  ├─ library3d.js                       Three.js 书架空间 / 浮空素材卡 / 古印 / Bloom（相机路径重定时到 100s）
│  └─ vendor/                            three r160 + postprocessing（本地化）
├─ assets/
│  ├─ fonts/                             JetBrains Mono / Space Grotesk / Noto Sans SC / Noto Serif SC
│  ├─ library/                           12 张真实候选图 + 3D 卡片图 + checkout CREDITS.md
│  └─ engine/                            引擎生成参考联系表 + checkout #93
├─ tools/
│  ├─ make_keyframe.py                   生成 output/gothic_keyframe.png
│  ├─ make_audio.py                      从零合成配乐 + 音效、总线压缩/限幅、loudnorm、频谱图
│  ├─ render.py                          Playwright + CDP → ffmpeg（H.264 + AAC，可带 --audio）
│  ├─ snap.py                            任意时间点全分辨率抽帧 / 联系表
│  └─ qa_sheet.py                        成片 QA 联系表 + 边界表 + 海报
├─ build/
│  ├─ engine_demo/                       真实 checkout / import / stats / search 记录
│  ├─ audio/                             score_raw.wav / score.wav / spectrogram.png
│  ├─ qa_contact_sheet.jpg / qa_boundaries.jpg / render_v3.log
│  └─ snaps/                             版本迭代抽帧
├─ CREDITS.md
└─ README.md
```

## 复现

依赖：macOS + Google Chrome、`ffmpeg`（`/opt/homebrew/bin/ffmpeg`）、Python 3.12。

```bash
cd '/Users/dino/Documents/Animation视频/engine-广告'
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python playwright pillow numpy

# 生成 agent 构建的新素材 keyframe
.venv/bin/python tools/make_keyframe.py

# 合成 100s 原创配乐 + 音效（并做压缩 / 限幅 / loudnorm / 频谱图）
.venv/bin/python tools/make_audio.py

# 任意时间点抽帧
.venv/bin/python tools/snap.py 11.5 21 31 41 51 63 75 92 99 --sheet build/check.jpg --cols 3

# 渲染成片（页面通过 seek(t) 确定性驱动，音画在 ffmpeg 中合流）
.venv/bin/python tools/render.py --out out/asset-engine_ad_1080p.mp4 --crf 19 --preset slow \
  --audio build/audio/asset_engine_score.wav

# 从成片抽 QA 表 + 边界表 + 海报
.venv/bin/python tools/qa_sheet.py --poster-time 99.2
```

## QA（最终成片实测）

**主成片 `out/asset-engine_ad_1080p.mp4`**

| 项目 | 实测 |
|---|---|
| 时长 / 帧率 | **100.000s（1:40）**，30fps，3000 帧 |
| 画面 | 1920×1080，H.264 High，yuv420p，BT.709（primaries / transfer / matrix 均标注），limited range |
| 音频 | AAC、48kHz、立体声 2ch；−15.5 LUFS / LRA 3.1 LU / 真峰值 −1.4 dBFS；`silencedetect(n=-45dB,d=0.8)` 0 命中 |
| 大小 / 码率 | **58,439,850 bytes（≈55.7 MiB / 58.4 MB）**，4.68 Mbps（视频 4.47 + 音频 0.20） |
| 黑帧 / 定格 | `blackdetect(d=0.4,pix_th=0.06)` 与 `freezedetect(n=-50dB,d=1.2)` 均 **0 命中** |
| 渲染耗时 | 3000 帧约 127.4s（`build/render_v3.log`） |

**分享版 `out/asset-engine_ad_1080p_share.mp4`**

| 项目 | 实测 |
|---|---|
| 规格 | 100.000s，1920×1080，30fps，H.264 High，yuv420p，BT.709 limited，AAC 48kHz 立体声 128k |
| 大小 / 码率 | **32,393,910 bytes（≈30.9 MiB / 32.4 MB）**，2.59 Mbps |
| 响度 | −15.5 LUFS / LRA 3.1 / 真峰值 −1.4 dBFS |
| 黑帧 / 定格 | `blackdetect(d=0.4,pix_th=0.06)` 与 `freezedetect(n=-50dB,d=1.2)` 均 **0 命中** |

**配乐母带 `build/audio/asset_engine_score.wav`**

| 项目 | 实测 |
|---|---|
| 规格 | 100.000s，48kHz，24-bit，立体声；28,800,102 bytes |
| 响度 | −15.5 LUFS / LRA 3.1 LU / 真峰值 −1.4 dBFS；`loudnorm` Linear 模式 |
| 分段 RMS | S0 −21.1 → S1 −17.5 → S2 −16.8 → S3 −16.7 → S4 −16.7 → S5 −16.7 → S6 −16.6 → S7 −17.5 dBFS，呈前轻后稳的推进 |
| 首尾 | 开头 0.25s 淡入；结尾 2.8s 淡出；无静音空洞 |

**抽帧与人工复核**

- `build/qa_contact_sheet.jpg`：44 帧，覆盖 8 个段落；`build/qa_boundaries.jpg`：42 帧，覆盖 7 个场景边界与搜索聚焦、构建分层、计数落点、品牌揭示等关键帧。
- `out/asset-engine_ad_poster.jpg`：99.2s 片尾定格（1920×1080，含许可注脚）。
- 内容复核：00 三条 human→agent 指令逐字显示；01 人类任务卡与 agent 自己解析/规划；02 四卡 + 六节链 + 加速金句；03 12 格真实素材与 #93 聚焦；04 三层素材 rail + keyframe 逐层构建 + `CREDITS.md`；05 计数 `32,476→32,477`、真实 import 字段与二次搜索命中；06 飞轮与因果句；07 收束与 repo/CTA。
- 右上角 `SEQ 0x/08` 已移除（源码 `grep -nE 'SEQ|hud-tr|hudTr' src` 为空）。
- 压缩版初测曾在 21.4–22.8s 抓到一段定格（Handoff 尾部静止）；已在该段加入持续 chip 高亮 / 动态省略号 / 脉动光，重新渲染主片与分享版后复测均 **0 命中**。
