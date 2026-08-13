# 合成总监——动画流水线

## 何时使用

渲染动画时，应重点保证文字锐利度、时间完整性和稳定一致的输出节奏。对于 `image_animation` 路径，此阶段还包括构建合成 JSON、获取音乐、执行渲染前校验，以及进行渲染后自审。

## 运行时路由（必须作为第一步）

开始任何其他工作之前，先读取 `edit_decisions.render_runtime`。该值已在提案阶段锁定，**绝不能静默更改**。本 skill 后续内容默认 `render_runtime="remotion"`（本流水线的默认值）。如果提案锁定了其他运行时：

- **`render_runtime="hyperframes"`**——使用 HTML/CSS/GSAP 渲染。不要执行下文针对 Remotion 的部分（`public/` 素材暂存、Remotion 合成 JSON）。应改为：
  1. 阅读 `skills/core/hyperframes.md`，了解完整路由模型；
  2. 阅读 `.agents/skills/hyperframes/SKILL.md` 和 `.agents/skills/hyperframes-cli/SKILL.md`，了解创作契约和 CLI 用法；
  3. 调用 `video_compose`，并设置 `edit_decisions.render_runtime="hyperframes"`——它会委托给 `hyperframes_compose`。后者负责在 `projects/<name>/hyperframes/` 下物化工作区，依次执行 `hyperframes lint → validate → render`，并返回 MP4 路径；
  4. 渲染之前，`hyperframes lint` 和 `hyperframes validate` 都必须通过。绝不能跳过 validate；迭代期间可以通过 `skip_contrast=true` 暂缓对比度检查，但最终交付时不允许。
- **`render_runtime="ffmpeg"`**——只进行简单拼接/裁剪，不执行合成。直接调用 `video_compose`；它不会自动升级到 Remotion。
- **运行时不可用**——不要静默切换到其他引擎。按照 `AGENT_GUIDE.md` 中“Escalate Blockers Explicitly”的要求，把阻塞问题明确呈现给用户；只有在用户批准并把选择记录为 decision_log 中的 `render_runtime_selection` 决策后，才能切换。

不同运行时的渲染后自审（final_review）完全相同——都要执行相同的 ffprobe 探测、抽帧、音频抽查和交付承诺保持检查。`final_review.checks.promise_preservation.render_runtime_used` 必须等于实际运行的运行时。

调用 `video_compose.execute()` 时，**必须传入 `proposal_packet`**。这样工具才能直接比较提案锁定的运行时与 `edit_decisions` 中记录的运行时；如果二者不同，就把 `runtime_swap_detected` 设为 `true`。如果不传，该检查会被标记为 `skipped`，此时只能依赖 reviewer skill 通过跨产物比较发现运行时替换。

## 前置条件

| 层级 | 资源 | 用途 |
|------|------|------|
| Schema | `schemas/artifacts/render_report.schema.json` | 产物校验 |
| 前序产物 | `state.artifacts["edit"]["edit_decisions"]`、`state.artifacts["assets"]["asset_manifest"]` | 时间计划和素材文件 |
| 工具 | `video_compose`、`audio_mixer`、`video_stitch` | 最终组装 |
| 工具 | `composition_validator` | 渲染前校验（强制） |
| 工具 | `audio_probe` | 音乐时长检查 |
| Playbook | 当前启用的风格 playbook | 渲染一致性 |
| 参考 | `remotion-composer/public/demo-props/mori-no-seishin.json` | 合成 JSON 格式参考 |
| 参考 | `skills/core/remotion.md` | Remotion 模式、anime_scene 类型和关键约束 |

## 流程

### 1. 确保素材位于 Remotion 的 Public 目录中

**关键要求：**Remotion 只能通过 `staticFile()` 访问文件，而 `staticFile()` 从 `remotion-composer/public/` 解析路径。生成的图片和音乐文件在渲染之前必须复制或创建符号链接到该目录。

```
项目结构：
  projects/<name>/assets/images/*.png     ← 图片生成位置
  remotion-composer/public/<name>/*.png   ← Remotion 读取位置

要求：把图片和音乐都复制或创建符号链接到 public/<project-name>/
```

合成 JSON 中的图片路径相对于 `remotion-composer/public/`：
```json
"images": ["deep-ocean/scene1-a.png", "deep-ocean/scene1-b.png"]
"src": "deep-ocean/ambient-music.mp3"
```

**如果跳过此步骤，渲染会因文件缺失而失败，或者产生黑帧。**

### 2. 构建合成 JSON（image_animation 路径）

对于 `anime_scene` 合成，在 `remotion-composer/public/demo-props/<name>.json` 创建 JSON 文件。

**必需结构：**

```json
{
  "cuts": [
    {
      "id": "scene-1-name",
      "source": "",
      "in_seconds": 0,
      "out_seconds": 5,
      "type": "anime_scene",
      "images": ["<project>/<image-a>.png", "<project>/<image-b>.png"],
      "animation": "<camera-motion>",
      "particles": "<particle-type>",
      "particleColor": "#HEXCOLOR",
      "particleCount": 20,
      "particleIntensity": 0.5,
      "backgroundColor": "#0A0A1A",
      "vignette": true,
      "lightingFrom": "rgba(r,g,b,a)",
      "lightingTo": "transparent"
    }
  ],
  "overlays": [...],
  "audio": { "music": { "src": "<project>/music.mp3", "volume": 0.15, "fadeInSeconds": 2, "fadeOutSeconds": 3 } }
}
```

**Prop 名称参考（JSON 字段 → AnimeScene prop）：**

| JSON 字段 | 类型 | 可用值 | 必填 |
|-----------|------|--------|------|
| `type` | string | `"anime_scene"` | 是 |
| `images` | string[] | 相对于 `public/` 的 1–4 个图片路径 | 是 |
| `animation` | string | `zoom-in`、`zoom-out`、`pan-left`、`pan-right`、`ken-burns`、`drift-up`、`drift-down`、`parallax`、`static` | 否（默认：`ken-burns`） |
| `particles` | string | `fireflies`、`petals`、`sparkles`、`mist`、`light-rays` | 否 |
| `particleColor` | string | 十六进制颜色 | 否（默认：`#FFE082`） |
| `particleCount` | number | 1–50 | 否（默认：20） |
| `particleIntensity` | number | 0–1 | 否（默认：0.6） |
| `backgroundColor` | string | 场景背景的十六进制颜色 | 否（默认：`#0A0A1A`） |
| `vignette` | boolean | 电影式暗角叠加层 | 否（默认：true） |
| `lightingFrom` | string | 起始渐变颜色（`rgba(...)` 或 `transparent`） | 否 |
| `lightingTo` | string | 结束渐变颜色 | 否 |

**参考：**完整可运行示例参见 `mori-no-seishin.json`（吉卜力森林）和 `deep-ocean.json`（水下生物发光）。

### 3. 获取音乐并寻找最佳偏移位置

使用 `tools/audio/pixabay_music.py` 查找与情绪相符的免版税氛围音乐。

**下载后，必须执行音频能量分析：**

```python
from tools.analysis.audio_energy import AudioEnergy
result = AudioEnergy().execute({
    "input_path": "path/to/music.mp3",
    "video_duration_seconds": 30,  # 你的视频时长
})
data = result.data
print(f"建议偏移：{data['recommended_offset_seconds']} 秒")
print(f"原因：{data['offset_reason']}")
print(f"是否需要循环：{data['needs_loop']}")
```

该工具会：
1. **寻找最佳片段**——分析每秒响度，并寻找平均能量最高、时长为 N 秒的窗口。氛围音乐经常具有 10–30 秒安静前奏，之后主旋律才进入；
2. **建议是否循环**——如果从偏移点开始计算的剩余音乐短于视频，它会提示启用循环。

**把偏移应用到合成 JSON：**

```json
"audio": {
  "music": {
    "src": "project/music.mp3",
    "volume": 0.15,
    "fadeInSeconds": 2,
    "fadeOutSeconds": 3,
    "offsetSeconds": 55,
    "loop": false
  }
}
```

- `offsetSeconds`——从音乐的该时间点开始播放（跳过安静前奏）；
- `loop`——如果剩余音乐短于视频，则设为 `true`。

**如果工具返回 `needs_loop: true`：**在合成 JSON 中设置 `"loop": true`。Remotion 会无缝循环音频，并在每次循环中重新应用音量淡化。

### 4. 渲染前校验（强制执行——没有例外）

每次渲染之前都要运行 `composition_validator`：

```python
from tools.analysis.composition_validator import CompositionValidator
result = CompositionValidator().execute({
    "composition_path": "remotion-composer/public/demo-props/<name>.json",
    "assets_root": "remotion-composer/public",
})
# 只有 result.data["valid"] 为 True，才能继续
```

它可以发现：
- 会导致黑帧或渲染错误的图片/音频缺失；
- 无效的剪辑时间（out ≤ in）；
- 音频时长超过视频总时长。

**如果校验失败，必须先修复问题，再开始渲染。不要渲染无效合成。**

### 5. 保持运动时间设计

不要让导出设置或粗心的合成操作改变停留、错开出现和场景转场的感知时间。

### 6. 保护文字与图解锐利度

动画在导出阶段常因文字发虚、细线模糊或移动端构图过于拥挤而失败。

### 7. 渲染

```bash
cd remotion-composer
npx remotion render Explainer \
  --props="public/demo-props/<name>.json" \
  --output="<output-path>/final.mp4" \
  --codec=h264 --crf=18
```

**注意：**Composition 名称是 `Explainer`，不是 `ExplainerVideo`。不要把 `src/index.ts` 指定为入口——Remotion 会自动发现它。

### 8. 渲染后自审（强制执行）

渲染完成后，从每个场景中段抽取画面并进行视觉检查：

```bash
# 从每个场景中段抽取一帧
ffmpeg -y -i final.mp4 \
  -vf "select='eq(n\,75)+eq(n\,225)+eq(n\,375)+eq(n\,525)+eq(n\,675)+eq(n\,825)'" \
  -vsync vfr frames/scene_%02d.png
```

**逐帧检查：**
- [ ] 图片可见，不是黑帧或过暗画面；
- [ ] 粒子已经渲染（能够看到闪光、萤火虫等）；
- [ ] 镜头运动清楚可见（构图与静态画面不同）；
- [ ] 叠加层在正确时刻显示，文字干净；
- [ ] 各场景调色板一致；
- [ ] 暗角形成电影式景深感。

**同时检查输出文件：**
```bash
ffprobe -v quiet -print_format json -show_format -show_streams final.mp4
```
- 时长是否处于目标值的 ±5% 范围内？
- 分辨率是否为 1920×1080？
- 是否存在音频流？

**如果发现问题：**识别原因（图片缺失、时间错误、渲染异常），并在向用户展示之前修复。

### 9. 使用渲染元数据

建议使用的元数据键：

- `render_fps`
- `sharpness_checks`
- `safe_zone_checks`
- `variant_outputs`

## 常见问题

- **忘记把素材复制到 `remotion-composer/public/`**——这是渲染失败的首要原因。图片生成在 `projects/<name>/assets/`，但 Remotion 从 `public/` 读取。
- 渲染后文字发软或出现锯齿。
- 压缩设置损坏图解细节。
- 预览版与最终版之间的场景节奏发生变化。
- **跳过 `composition_validator`**——它可以在浪费渲染时间之前发现缺失文件、错误时间和音频不匹配。
- **不抽帧进行自审**——在视觉检查帧之前，渲染完成并不等于“制作完成”。黑帧、粒子缺失或图片不可见等问题，仅从文件大小通常无法发现。
- **在场景级时间计算中使用 `useVideoConfig()` 返回的 `durationInFrames`**——该值是整个 Composition 的总时长，而不是当前场景 Sequence 的时长。参见 `skills/core/remotion.md` 中的 Critical Constraints。
