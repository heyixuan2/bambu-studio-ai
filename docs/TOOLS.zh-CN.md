# 工具

[English](TOOLS.md)

这个 Skill 是一组普通的 Python 工具，加上一份 [SKILL.md](../SKILL.md)，告诉 AI 什么时候用哪个、什么时候该停下来问你。

## 首次使用先发现本机能力

将 `SKILL` 设为这份 Skill 的根目录。在任意工作目录执行

```bash
"$SKILL/.venv/bin/python" "$SKILL/scripts/doctor.py" --json
```

Windows 用 `.venv\Scripts\python.exe`。去掉 `--json` 查看中文指引。先读 `capabilities`、`fixes` 和 `commands`。
探测检查本地文件和预设，不运行 Studio、不连接设备。AMS 只报告可能的配置来源，不读取密钥或确认料槽。
版本缺少可信元数据时留空。选择已确认的机型，用实际模型路径替换示例参数，再执行返回的 prepare 命令。

**先看预览**。将 JSON 的 `preview_file` 交给用户在本地浏览器中查看。单件可切换模型、支撑和可用的按压分析，
标记为有限元估算的值只供比较。多件可按日期或编号检索、旋转、缩放和点选，查看喷嘴和材料、时间、克数、擦料塔净距及几何提示。
橙色代表需复核的零件。高宽比和小底面标记提示检查附着，不能据此推断应力。批量暂不验证逐件承重或插接强度。
同时展示 JSON 的 `warnings` 和可选的 `ams`，无 AMS 信息时请用户核对料槽。

用户决定打开后，用 doctor 给出的 `bambu.py open` 命令，传实际的 `project_file` 修改工程，或传
`print_ready_file` 在 Studio 中检查已切片文件。无需 Computer Use。打开不会启动打印，最后由用户本人操作。

| 能力 | 工具 | 说明 |
|---|---|---|
| 模型搜索 | `search.py` | MakerWorld 与 Printables 并行搜索，带下载量、点赞数和许可协议 |
| 建模 | `cad.py` | 运行 AI 写的 build123d、manifold3d、trimesh 或 Blender 代码，单位毫米，只保存封闭的实体 |
| 扫描 | `scan.py` | 实物的视频或照片 → 按真实高度缩放的模型（仅 Mac，实验功能） |
| **打印准备** | `prepare.py` | 和需求比对，逐个切片比较摆放 × 支撑，计算拆支撑会不会断，选出最好的，写出可直接打印的文件 |
| 比对 | `verify.py` | 尺寸、圆孔、件数、壁厚对照打印规格卡；轮廓对照照片 |
| 风险图 | `risk.py` | 3D 页面：哪些支撑会弄断零件，哪里一推就断 |
| 越用越准 | `calibrate.py`、`results.py` | 用测试件量出支撑粘得多牢；记录每次打印结果，只存本地 |
| 可打印性 | `analyze.py` | 7 项检查并公开评分细则、分级自动修复、自动摆放、说明单位假设 |
| 多色 | `colorize` | 贴图 → 已上色的 Bambu Studio 工程文件，最多 8 色 AMS，按 CIEDE2000 匹配拓竹耗材 |
| 预览 | `preview.py` | PNG 与 360° 转台 GIF，可用 Blender、Bambu Studio 或内置渲染器；核对尺寸 |
| 切片 | `slice.py` | 只按你给的设置切片，不挑方案：层高、墙数、填充、支撑、打印板（[可用设置](../references/print-settings.md)） |
| 打印机 | `bambu.py` | 状态、进度、AMS 耗材（只读），打开 Bambu Studio |
| 监控 | `monitor.py` | 等待打印开始、进度播报、暂停 / 故障 / HMS / 卡住提醒 |
| 设置 | `configure.py`、`doctor.py` | 不用手改 JSON；依赖诊断 |

## 可选程序

| 工具 | 解锁 | 安装 |
|---|---|---|
| [Bambu Studio](https://bambulab.com/zh/download/studio) | **`prepare.py` 必需**：切片、支撑、风险图、打印 | 官网安装包 |
| [Blender 4+](https://www.blender.org/download/) | 摆件和有机造型；更精美的预览和转台动图 | 官网安装包 / `brew install --cask blender` |
| Xcode 命令行工具（Mac） | 从视频或照片扫描 | `xcode-select --install` |
| [build123d](https://build123d.readthedocs.io) | 带圆角的精确 CAD，可导出 STEP | `pip install build123d` |
| `pymeshlab` | 更深度的网格修复 | `pip install pymeshlab` |

## 不用 AI，直接用命令行

每个工具都是普通命令，都有 `--help`：

```bash
python3 scripts/search.py "花瓶" --limit 3
python3 scripts/cad.py hook.py -o hook.stl                     # 运行建模代码并检查形状
python3 scripts/prepare.py hook.stl --printer A1 --material "PLA Basic"
python3 scripts/preview.py hook.stl --views turntable
python3 scripts/bambu.py open hook_sliced.gcode.3mf            # 打开就是切好的
python3 scripts/results.py add hook_sliced.gcode.3mf --printed yes --supports easy
python3 scripts/monitor.py --wait-start 30 --interval 300
```

## 文件放在哪

| 内容 | 位置 | 覆盖方式 |
|---|---|---|
| 设置、密钥、打印记录 | `~/.bambu-studio-ai/` | `BAMBU_STUDIO_AI_HOME` |
| 监控日志 | 当前目录下的 `./bambu-output/` | `BAMBU_OUTPUT_DIR` |

### 多耗材与合盘

对本 Skill 生成的多色 3MF，按工程索引给出完整预设列表。同色也可选不同材料。H2D 的
`--nozzle-map 1,2,2` 表示左、右、右。物理槽位另行核对。示例假定模型已给擦料塔预留空间。

```bash
python3 scripts/prepare.py city.3mf --printer H2D --filaments "PLA Matte" "PLA Tough+" "Generic PLA" --nozzle-map 1,2,2 --tower-xy 191 273 --ams-snapshot trays.json --json
python3 examples/token-city/token_city.py --json quarter 2026-Q4 --synthetic
```

默认离线。只有明确加 `--ams` 才通过只读 MQTT 获取状态。缺少余量克数时要称重，百分比
不足以判断。按需加 `--open project` 或 `--open print` 在准备成功后打开工程或打印文件，
打印由使用者启动。详见[耗材与快照格式](../references/multicolor.md)。

季度命令默认预留 6 mm 件间距，超容时逐盘准备。查看装配 JSON 的日期、行列、估值标记和
每盘风险表。支撑拆除、受力与真实插接不能从合盘几何检查推出。打印后用 `results.py add`
记录松紧，实测值和试片标称值分开填写。下次要明确加 `--use-fit` 选择成功记录，
见[季度示例](../examples/token-city/README.md)。
