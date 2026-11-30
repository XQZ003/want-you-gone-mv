# Want You Gone v16

![Want You Gone v16 cover](docs/cover.jpg)

An unofficial, single-take 3D music video for *Portal 2*, built in Blender with Python.

[Bilibili](https://www.bilibili.com/video/BV1KsySzLEsi) · `<YouTube link>`

## English

### Film and source

The timeline uses `frame = 14 + 18 × beat` at 30 fps. Frames 0–4550 give 4,551 frames (2:31.70). The set registry in `blender/wyg/sets/__init__.py` orders the sets `s00` through `s28`. The v16 loader resolves each set and shared module through v16, v15, v14, then `blender/wyg`. Sets hand off their positions and visibility through the shared stage and camera modules. Their camera keys are baked into one continuous camera path.

| Directory | Purpose |
| --- | --- |
| `versions/v16/` | Current Blender launcher, scene revisions, chunk rendering, segment samples, reel and master encoding |
| `versions/v15/`, `versions/v14/` | Inherited modules used by v16 |
| `blender/` | Scene assembly, timeline, camera, materials, props and reusable sets |
| `scripts/` | Picture finish, audio mix and optional local glyph generation |
| `analysis/` | Numeric timing data used by scene animation |
| `docs/` | Cover |

The picture finish runs through `post_v16 → post_v14 → post_v10`. It reuses the paint and grading tools in `scripts/`. `mix_v14.py` assembles the audio from local sources. `master.py` encodes the SDR master and also retains the historical HDR trial output.

### Local setup

- Install Blender **5.3** and FFmpeg with `libx264` and `libx265` (the v16 master used FFmpeg 7.1). Use Python **3.12** with `numpy`, `Pillow` and `opencv-python-headless` for the post tools. The Blender 5.3 build used for checks embeds Python 3.13.
- From a copy of *Portal 2* you own, use [SourceIO](https://github.com/REDxEYE/SourceIO) to import the original models, rigs, actions and materials into Blender. Save model libraries as `WYG_ASSETS/portal2/<name>.blend`, with corresponding maps in `portal2/textures/` and the project's upscaled maps in `portal2/textures_hq/`. The original Portal cake uses `WYG_ASSETS/portal1/cake.blend`. Match the object and action names expected by `blender/wyg/p2.py` and the sets.
- Keep the projector mesh archive `wall_emitter.npz`, its texture `wall_emitter01.png` and `caroline_print.png` in `WYG_ASSETS/v15/`. These were prepared separately from local game assets. Scenes also read local doodles and their manifest in `doodles/`, the `wind_v7/Bc/` wind field, and the NASA Blue Marble map under `cc0/nasa_bluemarble/`. The optional monitor feed reads `WYG_RENDERS/feeds/s20/atlas.png` and its sequence.
- Put downloaded Poly Haven assets under `WYG_ASSETS/cc0/polyhaven/<asset-id>/` and fonts under `WYG_ASSETS/fonts/`. Asset pages, font families, and licenses are listed in [THIRD_PARTY.md](THIRD_PARTY.md). For sound, put the local song FLAC under `WYG_ASSETS/audio/` with the filename defined in `scripts/mix_v14.py`, and the locally extracted game samples in `WYG_ASSETS/portal2_audio/`.
- `WYG_ROOT` defaults to the repository root. `WYG_ASSETS` and `WYG_RENDERS` default to its `assets/` and `renders/` directories. `WYG_BLENDER` and `WYG_FFMPEG` select the executables and default to `blender` and `ffmpeg` on `PATH`.
- Poly Haven material pages include [brushed_concrete](https://polyhaven.com/a/brushed_concrete), [corrugated_iron](https://polyhaven.com/a/corrugated_iron), [farm_furrows](https://polyhaven.com/a/farm_furrows), [wood_planks](https://polyhaven.com/a/wood_planks).
- HDRI pages include [grasslands_sunset](https://polyhaven.com/a/grasslands_sunset), [kloofendal_38d_partly_cloudy_puresky](https://polyhaven.com/a/kloofendal_38d_partly_cloudy_puresky), [kloofendal_48d_partly_cloudy_puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), [rustig_koppie_puresky](https://polyhaven.com/a/rustig_koppie_puresky), [syferfontein_18d_clear_puresky](https://polyhaven.com/a/syferfontein_18d_clear_puresky).
- Plant model and texture pages include [celandine_01](https://polyhaven.com/a/celandine_01), [dandelion_01](https://polyhaven.com/a/dandelion_01), [grass_medium_01](https://polyhaven.com/a/grass_medium_01), [grass_medium_02](https://polyhaven.com/a/grass_medium_02), [island_tree_01](https://polyhaven.com/a/island_tree_01), [island_tree_02](https://polyhaven.com/a/island_tree_02), [island_tree_03](https://polyhaven.com/a/island_tree_03), [shrub_03](https://polyhaven.com/a/shrub_03), [shrub_04](https://polyhaven.com/a/shrub_04), [sparse_grass](https://polyhaven.com/a/sparse_grass), [tree_small_02](https://polyhaven.com/a/tree_small_02).
- Font sources include [Barlow Condensed](https://github.com/jpt/barlow), [Inter Display](https://rsms.me/inter/), [Noto Sans SC](https://github.com/notofonts/noto-cjk), [Playfair Display](https://github.com/clauseggers/Playfair-Display), [Source Code Pro](https://github.com/adobe-fonts/source-code-pro).
- The 3D lyric elements and the 2D lyric overlay are off when `local/lyrics.json` is absent. To enable them, supply the original score format locally as an array of line records with `line`, `en`, `zh`, `b_start`, `b_end` and `words` (each word has `text` and `b`). Run `python scripts/glyph_cells.py` to generate the matching private glyph cache. Both files are ignored by Git.

### Rendering

Run these commands in PowerShell at the repository root. Point the asset variable to your existing local inputs.

```powershell
$env:WYG_BLENDER = 'blender'
$env:WYG_ASSETS = (Resolve-Path ./assets).Path
$env:WYG_RENDERS = Join-Path (Get-Location) 'renders'
& $env:WYG_BLENDER -b --factory-startup --python-exit-code 1 -P versions/v16/build.py -- --res4k --pct 25 --samples 24 --frames 215:215 --prune --out "$env:WYG_RENDERS/stills"

$env:WYG_LINEAR_DIR = Join-Path $env:WYG_RENDERS 'v16/master4k_linear'
$env:WYG_SHADOW_SCALE = '0.45'
python versions/v16/render_chunks.py v16/master4k --frames 2160:2375 --res4k --pct 100 --samples 24 --chunk 216 --jobs 2
python versions/v16/render_chunks.py v16/master4k --frames 3024:3671 --res4k --pct 100 --samples 24 --chunk 216 --jobs 2
Remove-Item Env:WYG_SHADOW_SCALE
python versions/v16/render_chunks.py v16/master4k --frames 0:4550 --res4k --pct 100 --samples 24 --chunk 216 --jobs 2
python scripts/mix_v14.py --out "$env:WYG_RENDERS/v16/samples/mix.wav"
python versions/v16/master.py "$env:WYG_RENDERS/v16/master4k" "$env:WYG_LINEAR_DIR" "$env:WYG_RENDERS/v16/masters"
```

For the final 4K SDR render, the production rerender used `WYG_SHADOW_SCALE=0.45` on frame ranges 2160–2375 and 3024–3671 to stay within EEVEE's shadow pool. Render those ranges first in a fresh output directory. The last chunk command fills the remaining frames.

The author directed and reviewed the film. Claude wrote the scene code, animation, cameras and post-production. Codex assisted with asset organization and rendering.

This is a noncommercial fan work unaffiliated with Valve. Rights to the music, characters and game assets belong to Valve and their respective creators.

## 中文

《传送门 2》非官方同人 MV，以 Blender 和 Python 制作，采用三维一镜到底。

[B 站](https://www.bilibili.com/video/BV1KsySzLEsi) · `<YouTube link>`

### 成片与源码

时间线按 `frame = 14 + 18 × beat` 对齐节拍，30 fps。帧号 0–4550，共 4,551 帧（2:31.70）。`blender/wyg/sets/__init__.py` 的场景注册表按顺序串起 `s00` 至 `s28`。v16 启动入口按 v16、v15、v14、`blender/wyg` 的顺序解析场景和公共模块。场景通过舞台和镜头模块交接空间位置与可见范围，镜头关键帧烘焙为一条连续路径。

| 目录 | 用途 |
| --- | --- |
| `versions/v16/` | 当前 Blender 入口、场景修订、分块渲染、片段小样、合集与母版编码 |
| `versions/v15/`、`versions/v14/` | v16 继承的模块 |
| `blender/` | 场景搭建、时间线、相机、材质、道具及公共场景 |
| `scripts/` | 画面后期、混音及可选本地字形生成 |
| `analysis/` | 驱动场景动画的纯数值时间表 |
| `docs/` | 封面 |

画面后期依次经过 `post_v16 → post_v14 → post_v10`，调用 `scripts/` 中的画面处理和调色工具。`mix_v14.py` 使用本地音源完成混音。`master.py` 编码 SDR 母版，同时保留历史 HDR 试验输出。

### 本地准备

- 安装 Blender **5.3** 和带 `libx264`、`libx265` 的 FFmpeg（v16 母版使用 FFmpeg 7.1）。外部后期工具使用 Python **3.12**，安装 `numpy`、`Pillow` 和 `opencv-python-headless`。本次核验所用的 Blender 5.3 内置 Python 3.13。
- 使用自己拥有的《传送门 2》，用 [SourceIO](https://github.com/REDxEYE/SourceIO) 将模型、骨骼、动作和材质导入 Blender。按 `WYG_ASSETS/portal2/<name>.blend` 保存模型库，贴图放入 `portal2/textures/`，项目的高分辨率贴图放入 `portal2/textures_hq/`。《传送门》初代的蛋糕放在 `WYG_ASSETS/portal1/cake.blend`。对象与动作名称按 `blender/wyg/p2.py` 和场景模块的引用准备。
- 在 `WYG_ASSETS/v15/` 放入另行从本地游戏素材制作的 `wall_emitter.npz`、`wall_emitter01.png` 和 `caroline_print.png`。场景还读取 `doodles/` 中的插画与清单、`wind_v7/Bc/` 风场和 `cc0/nasa_bluemarble/` 下的 NASA 蓝色弹珠贴图。可选监视器画面读取 `WYG_RENDERS/feeds/s20/atlas.png` 和相应序列。
- Poly Haven 素材按 `WYG_ASSETS/cc0/polyhaven/<asset-id>/` 存放，字体放在 `WYG_ASSETS/fonts/`。素材页、字体家族和许可见 [THIRD_PARTY.md](THIRD_PARTY.md)。混音时将本地歌曲 FLAC 放在 `WYG_ASSETS/audio/`，文件名按 `scripts/mix_v14.py`，本地提取的游戏音效放在 `WYG_ASSETS/portal2_audio/`。
- `WYG_ROOT` 默认是仓库根，`WYG_ASSETS` 和 `WYG_RENDERS` 默认使用根目录下的 `assets/` 和 `renders/`。`WYG_BLENDER` 与 `WYG_FFMPEG` 用于指定可执行文件，默认从 `PATH` 调用 `blender` 和 `ffmpeg`。
- Poly Haven 材质页包括 [brushed_concrete](https://polyhaven.com/a/brushed_concrete), [corrugated_iron](https://polyhaven.com/a/corrugated_iron), [farm_furrows](https://polyhaven.com/a/farm_furrows), [wood_planks](https://polyhaven.com/a/wood_planks)。
- HDRI 素材页包括 [grasslands_sunset](https://polyhaven.com/a/grasslands_sunset), [kloofendal_38d_partly_cloudy_puresky](https://polyhaven.com/a/kloofendal_38d_partly_cloudy_puresky), [kloofendal_48d_partly_cloudy_puresky](https://polyhaven.com/a/kloofendal_48d_partly_cloudy_puresky), [rustig_koppie_puresky](https://polyhaven.com/a/rustig_koppie_puresky), [syferfontein_18d_clear_puresky](https://polyhaven.com/a/syferfontein_18d_clear_puresky)。
- 植物模型和贴图页包括 [celandine_01](https://polyhaven.com/a/celandine_01), [dandelion_01](https://polyhaven.com/a/dandelion_01), [grass_medium_01](https://polyhaven.com/a/grass_medium_01), [grass_medium_02](https://polyhaven.com/a/grass_medium_02), [island_tree_01](https://polyhaven.com/a/island_tree_01), [island_tree_02](https://polyhaven.com/a/island_tree_02), [island_tree_03](https://polyhaven.com/a/island_tree_03), [shrub_03](https://polyhaven.com/a/shrub_03), [shrub_04](https://polyhaven.com/a/shrub_04), [sparse_grass](https://polyhaven.com/a/sparse_grass), [tree_small_02](https://polyhaven.com/a/tree_small_02)。
- 字体来源包括 [Barlow Condensed](https://github.com/jpt/barlow), [Inter Display](https://rsms.me/inter/), [Noto Sans SC](https://github.com/notofonts/noto-cjk), [Playfair Display](https://github.com/clauseggers/Playfair-Display), [Source Code Pro](https://github.com/adobe-fonts/source-code-pro)。
- 缺少 `local/lyrics.json` 时，三维歌词元素及二维歌词层自动关闭。需要启用时，在本地提供原格式的行记录数组，每行有 `line`、`en`、`zh`、`b_start`、`b_end`、`words`，每个单词有 `text`、`b`。运行 `python scripts/glyph_cells.py` 生成配套的本地字形缓存。两份文件均由 Git 忽略。

### 渲染命令

在仓库根目录执行下列 PowerShell 命令，将资产路径指向已有的本地输入。

```powershell
$env:WYG_BLENDER = 'blender'
$env:WYG_ASSETS = (Resolve-Path ./assets).Path
$env:WYG_RENDERS = Join-Path (Get-Location) 'renders'
& $env:WYG_BLENDER -b --factory-startup --python-exit-code 1 -P versions/v16/build.py -- --res4k --pct 25 --samples 24 --frames 215:215 --prune --out "$env:WYG_RENDERS/stills"

$env:WYG_LINEAR_DIR = Join-Path $env:WYG_RENDERS 'v16/master4k_linear'
$env:WYG_SHADOW_SCALE = '0.45'
python versions/v16/render_chunks.py v16/master4k --frames 2160:2375 --res4k --pct 100 --samples 24 --chunk 216 --jobs 2
python versions/v16/render_chunks.py v16/master4k --frames 3024:3671 --res4k --pct 100 --samples 24 --chunk 216 --jobs 2
Remove-Item Env:WYG_SHADOW_SCALE
python versions/v16/render_chunks.py v16/master4k --frames 0:4550 --res4k --pct 100 --samples 24 --chunk 216 --jobs 2
python scripts/mix_v14.py --out "$env:WYG_RENDERS/v16/samples/mix.wav"
python versions/v16/master.py "$env:WYG_RENDERS/v16/master4k" "$env:WYG_LINEAR_DIR" "$env:WYG_RENDERS/v16/masters"
```

正式版 4K SDR 制作中，2160–2375 与 3024–3671 帧用 `WYG_SHADOW_SCALE=0.45` 重渲，以避免 EEVEE 阴影缓冲区溢出。请使用新的输出目录先渲这两个范围。最后一条分块命令会补齐剩余帧。

导演与审片由作者本人完成。场景代码、动画、镜头和后期由 Claude 编写，部分素材整理与渲染由 Codex 协助。

本片为非商业同人作品，与 Valve 无关。音乐、角色和游戏素材的版权归 Valve 与各自的原作者。
