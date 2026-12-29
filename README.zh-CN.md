<a id="top"></a>
<img src="docs/assets/readme-header-zh.svg" width="100%" alt="Bambu Lab AI">

<div align="center">

<img src="https://readme-typing-svg.demolab.com?font=Noto+Sans+SC&weight=600&size=19&duration=2800&pause=900&color=00AE42&center=true&vCenter=true&repeat=true&width=780&height=42&lines=%E2%80%9C%E7%BB%99%E6%88%91%E6%89%93%E4%B8%80%E5%8F%AA+6+cm+%E9%AB%98%E7%9A%84%E5%B0%8F%E7%8C%AB%E6%89%8B%E5%8A%9E%E2%80%9D;%E2%80%9C%E8%AE%BE%E8%AE%A1%E4%B8%80%E4%B8%AA%E5%8D%A1+32+mm+%E6%B0%B4%E7%AE%A1%E7%9A%84%E5%A2%99%E9%9D%A2%E6%94%AF%E6%9E%B6%EF%BC%8C%E4%B8%A4%E4%B8%AA+M4+%E8%9E%BA%E4%B8%9D%E5%AD%94%E2%80%9D;%E2%80%9C%E6%8B%86%E6%94%AF%E6%92%91%E7%9A%84%E6%97%B6%E5%80%99%E4%BC%9A%E4%B8%8D%E4%BC%9A%E5%BC%84%E6%96%AD%E5%AE%83%EF%BC%9F%E2%80%9D;%E2%80%9C%E6%89%93%E5%AE%8C%E4%BA%86%E5%90%97%EF%BC%9FAMS+%E9%87%8C%E8%A3%85%E7%9A%84%E4%BB%80%E4%B9%88%E8%80%97%E6%9D%90%EF%BC%9F%E2%80%9D" alt="示例对话">

<sub>开源仓库名：<b>Bambu Studio AI</b>（<code>bambu-studio-ai</code>）· <a href="README.md">English</a></sub>

<br><br>

[![拓竹官方精选](https://img.shields.io/badge/%E6%8B%93%E7%AB%B9%E5%AE%98%E6%96%B9%E7%B2%BE%E9%80%89-Skill_%E5%A4%A7%E8%B5%8F_2026-00AE42?style=for-the-badge&labelColor=060E1B)](https://xhslink.cn/o/6JZRUdwvZdC)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-SKILL.md-00AE42?style=for-the-badge&logo=markdown&logoColor=white&labelColor=060E1B)](https://agentskills.io)
[![Release](https://img.shields.io/github/v/release/heyixuan2/bambu-studio-ai?include_prereleases&style=for-the-badge&label=release&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/heyixuan2/bambu-studio-ai/ci.yml?style=for-the-badge&label=CI&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/actions/workflows/ci.yml)
[![Stars](https://img.shields.io/github/stars/heyixuan2/bambu-studio-ai?style=for-the-badge&logo=github&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-00AE42?style=for-the-badge&labelColor=060E1B)](LICENSE)

<br>

**装进你已经在用的 AI 助手**

[![Claude Code](https://img.shields.io/badge/Claude_Code-060E1B?style=for-the-badge&logo=claude&logoColor=white)](#三步开始)
[![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-060E1B?style=for-the-badge&logo=data:image/svg%2bxml;base64,PHN2ZyByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cGF0aCBmaWxsPSIjZmZmIiBkPSJNMjIuMjgyIDkuODIxYTUuOTg1IDUuOTg1IDAgMCAwLS41MTYtNC45MSA2LjA0NiA2LjA0NiAwIDAgMC02LjUxLTIuOUE2LjA2NSA2LjA2NSAwIDAgMCAxMS43MDggMGE2LjA2IDYuMDYgMCAwIDAtNS43OSA0LjIgNS45ODggNS45ODggMCAwIDAtNC4wMDUgMi45MDIgNi4wNTMgNi4wNTMgMCAwIDAgLjc0OCA3LjA5NyA1Ljk4IDUuOTggMCAwIDAgLjUxIDQuOTExIDYuMDUxIDYuMDUxIDAgMCAwIDYuNTE1IDIuOUE1Ljk4NSA1Ljk4NSAwIDAgMCAxMy4yNiAyNGE2LjA1NiA2LjA1NiAwIDAgMCA1Ljc3Mi00LjIwNiA1Ljk5IDUuOTkgMCAwIDAgMy45OTctMi45IDYuMDU2IDYuMDU2IDAgMCAwLS43NDctNy4wNzN6TTEzLjI2IDIyLjQzYTQuNDc2IDQuNDc2IDAgMCAxLTIuODc2LTEuMDRsLjE0MS0uMDgxIDQuNzc5LTIuNzU4YS43OTUuNzk1IDAgMCAwIC4zOTItLjY4MXYtNi43MzdsMi4wMiAxLjE2OGEuMDcxLjA3MSAwIDAgMSAuMDM4LjA1MnY1LjU4M2E0LjUwNCA0LjUwNCAwIDAgMS00LjQ5NCA0LjQ5NHpNMy42IDE4LjMwNGE0LjQ3IDQuNDcgMCAwIDEtLjUzNS0zLjAxNGwuMTQyLjA4NSA0Ljc4MyAyLjc1OWEuNzcxLjc3MSAwIDAgMCAuNzggMGw1Ljg0My0zLjM2OXYyLjMzMmEuMDguMDggMCAwIDEtLjAzMy4wNjJMOS43NCAxOS45NWE0LjUgNC41IDAgMCAxLTYuMTQtMS42NDZ6TTIuMzQgNy44OTZhNC40ODUgNC40ODUgMCAwIDEgMi4zNjYtMS45NzNWMTEuNmEuNzY2Ljc2NiAwIDAgMCAuMzg4LjY3Nmw1LjgxNSAzLjM1NS0yLjAyIDEuMTY4YS4wNzYuMDc2IDAgMCAxLS4wNzEgMGwtNC44My0yLjc4NkE0LjUwNCA0LjUwNCAwIDAgMSAyLjM0IDcuODcyem0xNi41OTcgMy44NTVsLTUuODMzLTMuMzg3TDE1LjExOSA3LjJhLjA3Ni4wNzYgMCAwIDEgLjA3MSAwbDQuODMgMi43OTFhNC40OTQgNC40OTQgMCAwIDEtLjY3NiA4LjEwNXYtNS42NzhhLjc5Ljc5IDAgMCAwLS40MDctLjY2N3ptMi4wMS0zLjAyM2wtLjE0MS0uMDg1LTQuNzc0LTIuNzgyYS43NzYuNzc2IDAgMCAwLS43NzYgMEw5LjQwOSA5LjIzVjYuODk3YS4wNjYuMDY2IDAgMCAxIC4wMjgtLjA2MWw0LjgzLTIuNzg3YTQuNSA0LjUgMCAwIDEgNi42OCA0LjY2em0tMTIuNjQgNC4xMzVsLTIuMDItMS4xNjRhLjA4LjA4IDAgMCAxLS4wMzgtLjA1N1Y2LjA3NWE0LjUgNC41IDAgMCAxIDcuMzc1LTMuNDUzbC0uMTQyLjA4TDguNzA0IDUuNDZhLjc5NS43OTUgMCAwIDAtLjM5My42ODF6bTEuMDk3LTIuMzY1bDIuNjAyLTEuNSAyLjYwNyAxLjV2Mi45OTlsLTIuNTk3IDEuNS0yLjYwNy0xLjV6Ii8+PC9zdmc+)](#三步开始)
[![Cursor](https://img.shields.io/badge/Cursor-060E1B?style=for-the-badge&logo=cursor&logoColor=white)](#三步开始)
[![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-060E1B?style=for-the-badge&logo=googlegemini&logoColor=white)](#三步开始)
[![Antigravity](https://img.shields.io/badge/Antigravity-060E1B?style=for-the-badge)](#三步开始)
[![GitHub Copilot](https://img.shields.io/badge/GitHub_Copilot-060E1B?style=for-the-badge&logo=githubcopilot&logoColor=white)](#三步开始)
[![还有 60 多种](https://img.shields.io/badge/%E8%BF%98%E6%9C%89_60_%E5%A4%9A%E7%A7%8D-00AE42?style=for-the-badge&labelColor=060E1B)](#安装细节)

</div>

<br>

<table align="center">
<tr>
<td width="38%" align="center" valign="middle">
<a href="https://xhslink.cn/o/6JZRUdwvZdC"><img src="docs/assets/bambu-skill-award-2026.jpg" alt="Bambu Lab AI · 我的拓竹 Skill 大赏（海报来自拓竹官方）" width="300"></a>
</td>
<td width="62%" valign="middle">

### 拓竹官方精选

入选 Bambu Lab 官方「**我的拓竹 Skill 大赏**」**首批精选作品**，官方海报名称为 **Bambu Lab AI**。

> *「从想法到成品，最少需要几步？这位拓竹玩家的答案是：一步。」*
> <br>—— 拓竹官方发布语

海报上那只黄色小人是真实打印件，由这个 skill 从生成到打印全程完成。

[**查看小红书原帖 →**](https://xhslink.cn/o/6JZRUdwvZdC)

<sub>海报 © Bambu Lab 拓竹科技，来自官方发布。</sub>

</td>
</tr>
</table>

<br>

## 一次对话长什么样

<table>
<tr>
<td width="58%" valign="top">

```text
你     我要一个装在桌子下面的耳机挂钩，两个 4.5 mm 螺丝孔，
       PLA，用 A1 打。

AI     我直接写 CAD 代码，侧躺着打，这样挂钩不会从层间断开。
       ✓ 84 × 46 × 28 mm，两个 4.5 mm 孔都在
       ✓ 封闭实体，壁厚都不小于 2 mm
       ✓ 3 种摆放 × 2 种支撑都实际切片比较过
       ✓ 拆支撑不会弄断它
       52 分钟，26 克。已经在 Bambu Studio 里打开，切好了。
       看一眼耗材和打印板，就可以点「打印」。

你     开始打了。

AI     打完告诉我支撑好不好拆，我记下来，下次更准。
```

</td>
<td width="42%" align="center" valign="middle">

<img src="docs/assets/demo-hook-turntable.gif" alt="preview.py 生成的耳机挂钩 360° 转盘渲染" width="100%">

<sub>对话里的挂钩，数字都是工具实际算出来的：AI 写代码（<a href="references/cad.md">代码在这里</a>），<code>cad.py</code> 运行，<code>prepare.py</code> 检查和切片，<code>preview.py</code> 渲染。还没有实际打印。</sub>

</td>
</tr>
</table>

---

## 它和别的工具有什么不同

**不用任何生成 API。** 模型由你的 AI 自己写代码做出来：零件用精确的 CAD，摆件用 Blender 脚本，
照着你的描述或照片来。日常小物件先搜 MakerWorld 和 Printables。在 Mac 上，绕着实物拍一段视频也能变成模型。
不需要 Meshy、Tripo，也不需要 API key。

**拆支撑会不会弄断它？** 工具读取 **Bambu Studio 真实生成的支撑**，逐处计算：拔的时候，是支撑先松，
还是零件先断。如果零件会断，就不给打印文件，只告诉你原因，再由 AI 去改模型。

**你始终在环。** 文件在 Bambu Studio 里打开就是切好的，层高、墙数、填充、支撑和打印板都已设好，由你看过之后亲手点「打印」。AI 可以
帮你盯着打印进度，但它没有能力开始、暂停或修改任何一次打印。

**你的 AI、你的打印机。** 用你已经在用的 AI 助手，通过你自己的网络只读打印机状态，
打印机保持正常模式，拓竹 Handy 和云打印照常可用。设置和打印记录都只存在
本地。没有账号、没有中转服务器、没有遥测。

---

## 3D 风险图

<p align="center"><img src="docs/assets/risk-map.jpg" width="100%" alt="一个装饰车轮的 3D 风险图：22 处支撑里有 11 处（红色）拆的时候会弄断零件"></p>

这个装饰车轮能正常切片，但算下来清理支撑时会断：22 处支撑里，有 11 处（红色）粘得比薄叶片能承受的更牢；
就算支撑几乎不粘，也还有 10 处会断。
`prepare.py` 会拒绝它，并指出哪里该加厚、哪里该拆开打印。每个零件都会得到这样一页，可以旋转，可以切换到
「Where it breaks」，也可以拖动滑块调整支撑粘得有多牢。

> **这些数字有多可靠。** 受力用有限元计算，和梁的理论公式对过。支撑粘得有多牢没有公开数据，
> 在你打印那个 35 分钟的测试件（`calibrate.py make`）之前都是假设值。请用它比较不同的设计，不要当成承重数据。
> 这套判断还没有和真实打印对照过，[记录你的打印结果](references/risk.md)能让它越来越准。

---

## 三步开始

**1. 把 skill 装进你的 AI 助手**

```bash
npx skills add heyixuan2/bambu-studio-ai
```

它会自动识别你装了哪些 AI 助手并放到正确位置。加 `-g` 装到全局。
[手动安装和各助手的目录 ↓](#安装细节)

也可以装成插件，以后由助手负责更新：

| 助手 | 命令 |
|---|---|
| Claude Code | `/plugin install bambu-studio-ai --marketplace heyixuan2/bambu-studio-ai` |
| Codex | 先 `codex plugin marketplace add heyixuan2/bambu-studio-ai`，再 `codex plugin add bambu-studio-ai@bambu-studio-ai` |
| Antigravity | 先 `git clone` 本仓库，再 `agy plugin install ./bambu-studio-ai` |

**2. 安装 Python 依赖**（skill 安装器只复制文件，不装 Python 包）

```bash
cd <skill 目录>                         # 例如 ~/.claude/skills/bambu-studio-ai
python3 -m pip install -r requirements.txt
python3 scripts/doctor.py               # 检查装了什么、缺什么
```

**3. 直接开口。** 搜模型、建模、检查马上就能用；切片和支撑计算需要装 Bambu Studio。要查看打印机状态的话，
跟 AI 说「帮我设置拓竹打印机」，它会一步步带你做。

---

## 选 v4 还是 v3？

`main` 是 v4。旧版保留在 [`v3` 分支](https://github.com/heyixuan2/bambu-studio-ai/tree/v3)，给还想用生成服务的人。

| | v4（`main`） | v3（`v3` 分支） |
|---|---|---|
| 模型从哪来 | 搜索、AI 写代码建模，或在 Mac 上扫描 | 搜索、Meshy / Tripo / Rodin，或 `parametric.py` |
| 建模要 API key 吗 | 不用 | 用生成服务时要自己的 key |
| 更适合 | 功能件和简单造型 | 精细手办、要很像照片的模型 |
| 和你的要求核对 | 尺寸、孔位、壁厚 | 只核对尺寸 |
| 多色 | 代码直接做出多种耗材的同一个零件，可带文字；也能给带贴图的模型分色 | 给带贴图的模型分色 |
| 支撑 | 比较多种摆放和支撑类型，并计算拆支撑会不会弄断零件 | 只提示悬空，不检查拆支撑 |
| 打开的文件 | 已切片，打印板、层高、墙数、填充和支撑都设好 | 用 Bambu Studio 标准设置切片 |
| 状态 | 当前版本，还没有经过真实打印验证 | 保持原样，不再加新功能 |

想装 v3：`npx skills add heyixuan2/bambu-studio-ai#v3`。命令有哪些变化，见[安装细节](#安装细节)里的「从 v3 升级」。

---

## 你可以这样说

| 做东西 | 检查 / 修模型 | 打印与监控 |
|---|---|---|
| 「给我打一只 6 cm 高的小猫手办」 | 「这个拆支撑的时候会不会断？」 | 「AMS 里现在装的什么耗材？」 |
| 「设计一个 60×40×30 mm 带盖的电子盒」 | 「缩放到 12 cm，看看 A1 Mini 放不放得下」 | 「打完了吗？」 |
| 「照着这张照片做一个，8 cm 高」 | 「把这个模型做成 4 色给 AMS Lite 用」 | 「帮我盯着这次打印，有问题告诉我」 |
| 「在 MakerWorld 上找个好用的理线器」 | 「这个用 ABS 在 P1S 上打没问题吧？」 | 「还要多久？喷嘴现在多少度？」 |
| 「建一个卡 32 mm 水管的墙面支架」 | 「打这个要多久、用多少耗材？」 | 「开始打印了告诉我」 |

---

## 示例：Token City

一块月历底板，每天一个插槽；每天用掉的 AI token 打印成一座小塔，用得越多塔越高。说「做我的一月底板」，得到检查过的
双色文件；说「做今天的塔」，它从你电脑上的会话日志里读 token 数字（不读对话内容）并做出塔。
见[使用说明](examples/token-city/README.md)（英文）。

---

## 它是怎么工作的

<p align="center"><img src="docs/assets/how-it-works-zh.svg" width="100%" alt="工作流程：获取模型（搜索、AI 写代码、照片或视频）→ 变得可打印（检查、试摆放和支撑、3D 风险图）→ 打印（在 Bambu Studio 里打开就是切好的，你点打印，AI 只读监控）"></p>

这个 skill 是一组普通的 Python 命令行工具，加上一份 `SKILL.md` 告诉 AI 什么时候用哪个、
哪一步必须停下来问你。AI 只在遇到 3D 打印任务时才加载它，细节文档（建模、扫描、风险、多色、
设置）只在需要的那一步才读。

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
| 切片 | `slice.py` | 只按你给的设置切片，不挑方案：层高、墙数、填充、支撑、打印板（[可用设置](references/print-settings.md)） |
| 打印机 | `bambu.py` | 状态、进度、AMS 耗材（只读），打开 Bambu Studio |
| 监控 | `monitor.py` | 等待打印开始、进度播报、暂停 / 故障 / HMS / 卡住提醒 |
| 设置 | `configure.py`、`doctor.py` | 不用手改 JSON；依赖诊断 |

---

## 支持的机型与环境

**支持 13 款拓竹机型：** A1 Mini · A1 · A2L · P1P · P1S · P2S · X1C · X1E · X2D · H2C · H2S · H2D · H2D Pro。
成型体积、温度上限、材料兼容性都取自 Bambu Studio 自己的数据（[参数表](references/model-specs.md)）。
较新的 H3C 和 P3C 暂不支持。

**运行环境：** macOS、Linux、Windows，Python 3.10+。以下都是可选的，装了就多一项能力：

| 工具 | 解锁 | 安装 |
|---|---|---|
| [Bambu Studio](https://bambulab.com/zh/download/studio) | **`prepare.py` 必需**：切片、支撑、风险图、打印 | 官网安装包 |
| [Blender 4+](https://www.blender.org/download/) | 摆件和有机造型；更精美的预览和转台动图 | 官网安装包 / `brew install --cask blender` |
| Xcode 命令行工具（Mac） | 从视频或照片扫描 | `xcode-select --install` |
| [build123d](https://build123d.readthedocs.io) | 带圆角的精确 CAD，可导出 STEP | `pip install build123d` |
| `pymeshlab` | 更深度的网格修复 | `pip install pymeshlab` |

---

## 接下来

先做真实打印：从切好的文件直接开打、支撑测试件，再攒够记录，算出一次成功率。之后是用拓竹专用支撑耗材做接触层、
涂抹式支撑和自动拆件。详见[路线图](docs/ROADMAP.md)。

---

## 隐私与安全

- **本地优先。** 打印机状态通过你自己的家庭网络读取，不经过任何第三方服务器。
- **密钥不出门。** 打印机访问码存在 `~/.bambu-studio-ai/.secrets.json`（权限 600），
  只会发给你的打印机。
- **不会偷偷开始打印。** 这个 skill 里没有任何能开始、暂停或修改打印的代码。打印由你在 Bambu Studio
  里点击开始；打印机保持正常模式，拓竹 Handy 照常可用。
- 所有会联网的端点都列在 [references/security.md](references/security.md)。

---

## 安装细节

<details>
<summary><b>手动安装（git clone）与各助手目录</b></summary>

克隆到你所用助手的 skills 目录，文件夹名**必须**是 `bambu-studio-ai`。

```bash
git clone https://github.com/heyixuan2/bambu-studio-ai.git ~/.claude/skills/bambu-studio-ai
```

| 助手 | 全局 | 单个项目 |
|---|---|---|
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| OpenAI Codex | `~/.codex/skills/` | `.agents/skills/` |
| Cursor | `~/.cursor/skills/` | `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` | `.agents/skills/` |
| Antigravity | `~/.gemini/config/skills/` | `.agents/skills/` |
| GitHub Copilot | `~/.copilot/skills/` | `.agents/skills/` |
| OpenCode | `~/.config/opencode/skills/` | `.agents/skills/` |
| Windsurf | `~/.codeium/windsurf/skills/` | `.windsurf/skills/` |
| Cline | `~/.agents/skills/` | `.agents/skills/` |
| Goose | `~/.config/goose/skills/` | `.goose/skills/` |
| OpenClaw | `~/.openclaw/skills/` | `skills/` |

大多数助手共用 `.agents/skills/`，在项目里克隆一次就能同时覆盖 Codex、Cursor、Gemini CLI、
Antigravity、Copilot、OpenCode、Cline、Amp。更新用 `npx skills update bambu-studio-ai` 或 `git pull`，
你的设置存在 skill 目录之外，更新不会覆盖。

</details>

<details>
<summary><b>Claude.ai / Claude 桌面版（上传）</b></summary>

把文件夹压缩后在 设置 → Capabilities → Skills 上传。搜索、建模和网格检查都能用；
切片、风险图和打印机状态需要你自己的电脑，请用本地助手（Claude Code、Codex、Antigravity 等）。

</details>

<details>
<summary><b>文件放在哪</b></summary>

| 内容 | 位置 | 覆盖方式 |
|---|---|---|
| 设置、密钥、打印记录 | `~/.bambu-studio-ai/` | `BAMBU_STUDIO_AI_HOME` |
| 监控日志 | 当前目录下的 `./bambu-output/` | `BAMBU_OUTPUT_DIR` |

</details>

<details>
<summary><b>不用 AI 助手，直接用命令行</b></summary>

每个工具都是普通命令行，带 `--help`：

```bash
python3 scripts/search.py "花瓶" --limit 3
python3 scripts/cad.py hook.py -o hook.stl                     # 运行建模代码并检查形状
python3 scripts/prepare.py hook.stl --printer A1 --material "PLA Basic"
python3 scripts/preview.py hook.stl --views turntable
python3 scripts/bambu.py open hook_sliced.gcode.3mf            # 打开就是切好的
python3 scripts/results.py add hook_sliced.gcode.3mf --printed yes --supports easy
python3 scripts/monitor.py --wait-start 30 --interval 300
```

</details>

<details>
<summary><b>从 v3 升级</b></summary>

- **去掉了生成服务。** `generate.py` 和 Meshy、Tripo、Rodin 三家接口都已删除，改由 AI 写代码建模。
  没下载完的任务请在升级前取回。以前存的 API key 不再使用，`configure.py show` 会列出来，方便你删除。
- **去掉了 `parametric.py`。** 改为由 AI 写 build123d 或 manifold3d 代码，用 `cad.py` 运行。
- **新的主命令是 `prepare.py`。** `analyze.py`、`slice.py`、`colorize`、`preview.py` 用法不变。
- 想留在 v3，请从 [`v3` 分支](https://github.com/heyixuan2/bambu-studio-ai/tree/v3)安装：`npx skills add heyixuan2/bambu-studio-ai#v3`。

</details>

<details>
<summary><b>从 v2 升级</b></summary>

依赖有变化，请重新运行 `python3 -m pip install -r requirements.txt`。用到已删除的选项时，程序会告诉你
该换成什么：

- **去掉了打印控制和云端登录。** 打印、暂停、取消请在 Bambu Studio 或拓竹 Handy 里操作。`bambu.py`
  保留 `status`、`ams`、`info` 和 `open`，`monitor.py` 只负责提醒。
- **切片**改用 Bambu Studio，不再用 OrcaSlicer；`--filament` 改名为 `--material`。
- **搜索**只查 MakerWorld 和 Printables，`--limit` 是总数，不再是每个网站的数量。
- **`colorize`** 直接输出已上色的 Bambu Studio 工程，不再需要 Blender。

</details>

<details>
<summary><b>从 v1.x（OpenClaw 版）升级</b></summary>

- 从 v2 起这是标准 Agent Skill，去掉了 OpenClaw 专用的安装元数据，Python 依赖请用
  `pip install -r requirements.txt` 安装。OpenClaw 仍然可以加载。
- 设置从 skill 目录移到了 `~/.bambu-studio-ai/`。旧文件仍会被读取，
  运行 `python3 scripts/configure.py migrate` 可以一键迁移。
- 输出目录从 `<skill>/output/` 改为 `./bambu-output/`。
- 需要 Python 3.10+。

</details>

---

## 许可证

MIT，见 [LICENSE](LICENSE)。从 Bambu Studio 复制的配置与设置文件沿用其 AGPL-3.0 许可证，见
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

<sub>Bambu Lab AI / Bambu Studio AI 是 TieGaier 的独立社区项目，获拓竹官方精选推荐，但并非拓竹科技
开发或官方支持的产品。"Bambu Lab" 与 "Bambu Studio" 为其所有者的商标。</sub>

<div align="center">
<br>

[回到顶部 ↑](#top)

</div>

<img src="docs/assets/readme-footer-zh.svg" width="100%" alt="">
