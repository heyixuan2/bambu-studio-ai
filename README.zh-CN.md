<p><picture>
<source media="(max-width: 600px) and (prefers-reduced-motion: reduce)" srcset="docs/assets/hero-mobile-still.webp">
<source media="(prefers-reduced-motion: reduce)" srcset="docs/assets/hero-still.webp">
<source media="(max-width: 600px)" srcset="docs/assets/hero-mobile.webp">
<img src="docs/assets/hero.webp" width="100%" alt="Bambu Lab AI。3D 打印的大字立在打印板上，绿、白、黑三色的竹屎先零星掉下几颗，然后突然掉下一大堆。">
</picture></p>

<div align="center">

<sub>开源仓库名：<b>Bambu Studio AI</b>（<code>bambu-studio-ai</code>）· <a href="README.md">English</a></sub>

<br>

[![拓竹官方精选](https://img.shields.io/badge/%E6%8B%93%E7%AB%B9%E5%AE%98%E6%96%B9%E7%B2%BE%E9%80%89-Skill_%E5%A4%A7%E8%B5%8F_2026-00AE42?style=for-the-badge&labelColor=060E1B)](https://xhslink.cn/o/6JZRUdwvZdC)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-SKILL.md-00AE42?style=for-the-badge&logo=markdown&logoColor=white&labelColor=060E1B)](https://agentskills.io)
[![Release](https://img.shields.io/github/v/release/heyixuan2/bambu-studio-ai?include_prereleases&style=for-the-badge&label=release&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/heyixuan2/bambu-studio-ai/ci.yml?style=for-the-badge&label=CI&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/actions/workflows/ci.yml)
[![Stars](https://img.shields.io/github/stars/heyixuan2/bambu-studio-ai?style=for-the-badge&logo=github&labelColor=060E1B&color=00AE42)](https://github.com/heyixuan2/bambu-studio-ai/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-00AE42?style=for-the-badge&labelColor=060E1B)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-00AE42?style=for-the-badge&logo=python&logoColor=white&labelColor=060E1B)](#使用前看一眼)

<br>

[![Claude Code](https://img.shields.io/badge/Claude_Code-060E1B?style=for-the-badge&logo=claude&logoColor=white)](#安装)
[![OpenAI Codex](https://img.shields.io/badge/OpenAI_Codex-060E1B?style=for-the-badge&logo=data:image/svg%2bxml;base64,PHN2ZyByb2xlPSJpbWciIHZpZXdCb3g9IjAgMCAyNCAyNCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cGF0aCBmaWxsPSIjZmZmIiBkPSJNMjIuMjgyIDkuODIxYTUuOTg1IDUuOTg1IDAgMCAwLS41MTYtNC45MSA2LjA0NiA2LjA0NiAwIDAgMC02LjUxLTIuOUE2LjA2NSA2LjA2NSAwIDAgMCAxMS43MDggMGE2LjA2IDYuMDYgMCAwIDAtNS43OSA0LjIgNS45ODggNS45ODggMCAwIDAtNC4wMDUgMi45MDIgNi4wNTMgNi4wNTMgMCAwIDAgLjc0OCA3LjA5NyA1Ljk4IDUuOTggMCAwIDAgLjUxIDQuOTExIDYuMDUxIDYuMDUxIDAgMCAwIDYuNTE1IDIuOUE1Ljk4NSA1Ljk4NSAwIDAgMCAxMy4yNiAyNGE2LjA1NiA2LjA1NiAwIDAgMCA1Ljc3Mi00LjIwNiA1Ljk5IDUuOTkgMCAwIDAgMy45OTctMi45IDYuMDU2IDYuMDU2IDAgMCAwLS43NDctNy4wNzN6TTEzLjI2IDIyLjQzYTQuNDc2IDQuNDc2IDAgMCAxLTIuODc2LTEuMDRsLjE0MS0uMDgxIDQuNzc5LTIuNzU4YS43OTUuNzk1IDAgMCAwIC4zOTItLjY4MXYtNi43MzdsMi4wMiAxLjE2OGEuMDcxLjA3MSAwIDAgMSAuMDM4LjA1MnY1LjU4M2E0LjUwNCA0LjUwNCAwIDAgMS00LjQ5NCA0LjQ5NHpNMy42IDE4LjMwNGE0LjQ3IDQuNDcgMCAwIDEtLjUzNS0zLjAxNGwuMTQyLjA4NSA0Ljc4MyAyLjc1OWEuNzcxLjc3MSAwIDAgMCAuNzggMGw1Ljg0My0zLjM2OXYyLjMzMmEuMDguMDggMCAwIDEtLjAzMy4wNjJMOS43NCAxOS45NWE0LjUgNC41IDAgMCAxLTYuMTQtMS42NDZ6TTIuMzQgNy44OTZhNC40ODUgNC40ODUgMCAwIDEgMi4zNjYtMS45NzNWMTEuNmEuNzY2Ljc2NiAwIDAgMCAuMzg4LjY3Nmw1LjgxNSAzLjM1NS0yLjAyIDEuMTY4YS4wNzYuMDc2IDAgMCAxLS4wNzEgMGwtNC44My0yLjc4NkE0LjUwNCA0LjUwNCAwIDAgMSAyLjM0IDcuODcyem0xNi41OTcgMy44NTVsLTUuODMzLTMuMzg3TDE1LjExOSA3LjJhLjA3Ni4wNzYgMCAwIDEgLjA3MSAwbDQuODMgMi43OTFhNC40OTQgNC40OTQgMCAwIDEtLjY3NiA4LjEwNXYtNS42NzhhLjc5Ljc5IDAgMCAwLS40MDctLjY2N3ptMi4wMS0zLjAyM2wtLjE0MS0uMDg1LTQuNzc0LTIuNzgyYS43NzYuNzc2IDAgMCAwLS43NzYgMEw5LjQwOSA5LjIzVjYuODk3YS4wNjYuMDY2IDAgMCAxIC4wMjgtLjA2MWw0LjgzLTIuNzg3YTQuNSA0LjUgMCAwIDEgNi42OCA0LjY2em0tMTIuNjQgNC4xMzVsLTIuMDItMS4xNjRhLjA4LjA4IDAgMCAxLS4wMzgtLjA1N1Y2LjA3NWE0LjUgNC41IDAgMCAxIDcuMzc1LTMuNDUzbC0uMTQyLjA4TDguNzA0IDUuNDZhLjc5NS43OTUgMCAwIDAtLjM5My42ODF6bTEuMDk3LTIuMzY1bDIuNjAyLTEuNSAyLjYwNyAxLjV2Mi45OTlsLTIuNTk3IDEuNS0yLjYwNy0xLjV6Ii8+PC9zdmc+)](#安装)
[![Cursor](https://img.shields.io/badge/Cursor-060E1B?style=for-the-badge&logo=cursor&logoColor=white)](#安装)
[![Gemini CLI](https://img.shields.io/badge/Gemini_CLI-060E1B?style=for-the-badge&logo=googlegemini&logoColor=white)](#安装)
[![Antigravity](https://img.shields.io/badge/Antigravity-060E1B?style=for-the-badge)](#安装)
[![GitHub Copilot](https://img.shields.io/badge/GitHub_Copilot-060E1B?style=for-the-badge&logo=githubcopilot&logoColor=white)](#安装)
[![还有 60 多种](https://img.shields.io/badge/%E8%BF%98%E6%9C%89_60_%E5%A4%9A%E7%A7%8D-00AE42?style=for-the-badge&labelColor=060E1B)](docs/INSTALL.md)

</div>

## 拓竹官方精选

<a href="https://xhslink.cn/o/6JZRUdwvZdC"><img src="docs/assets/bambu-skill-award-2026.jpg" align="left" width="168" alt="拓竹为“我的拓竹 Skill 大赏”制作的海报"></a>

> 从想法到成品，最少需要几步？这位拓竹玩家的答案是：一步。

入选拓竹 2026“我的拓竹 Skill 大赏”首批作品。海报上的黄色小人是真实打印件。

[看官方公告](https://xhslink.cn/o/6JZRUdwvZdC)

<br clear="left">

## 它给 AI 补上了什么

AI 已经会建模了，但它看不到模型上了打印机会怎样。这个 Skill 把 Bambu Studio、你的打印机数据和一套检查交给它。

| | 只用 AI，通常是 | 装上这个 Skill |
|---|---|---|
| **尺寸** | 相信自己写的代码 | 量做好的模型：尺寸、孔位、壁厚 |
| **摆放和支撑** | 靠猜 | 在 Bambu Studio 里切好几种，留下最好的 |
| **拆支撑** | 不考虑 | 算出[哪些支撑可能会弄断零件](references/risk.md)，先改设计再打 |
| **最后拿到** | 一个 STL，参数自己调 | 按你的打印机切好的文件，打印板、层高、壁数、AMS 颜色都设好 |
| **常见物件** | 每次从零建模 | 先去 MakerWorld 和 Printables 找现成的 |
| **打印过程中** | 看不到 | 读取进度，出问题就告诉你 |

## 安装

把这段话发给你的 AI：

```text
帮我安装这个 Skill：
https://github.com/heyixuan2/bambu-studio-ai
按里面的 docs/INSTALL.md 来做，
装好后问我用的是哪款拓竹打印机。
```

想自己动手装？看[安装说明](docs/INSTALL.md)。

## 说一句，做出来

<p><picture>
<source media="(max-width: 600px)" srcset="docs/assets/showcase-mobile-zh.webp">
<img src="docs/assets/showcase-zh.webp" width="100%" alt="一次打印成型、真能转的行星齿轮；16 厘米高的螺旋编织灯罩；四种颜色的山和湖；松果鳞片花盆；带螺纹盖的扭纹罐；把每天的 AI 用量变成一座城市">
</picture></p>

<sub>图片是渲染图。时间和用料来自 Bambu Studio，按 H2D 和 PLA 计算。都已切片检查，还没有实际打印。植物和灯泡不包含在内。<a href="examples/showcase/README.md">看代码</a></sub>

## 用起来是什么样

上面那个灯罩就是这样做出来的：

```text
你    用螺旋线编一个灯罩，15 厘米高，
      配 E27 LED 灯泡。

AI    第一版：模型封闭，壁厚没问题。
      但顶上那圈平边悬在空中，要 36 克支撑，
      其中 2 处拆的时候可能把网线拉断。

      我改成让网线两两相交收口，不要平边。

      第二版，16.5 厘米高：不用支撑。
      用料从 97 克降到 73 克，8 小时 17 分。
      已经在 Bambu Studio 里打开，
      核对耗材和打印板后，点打印就行。
```

## Token City

把你的 AI 用量变成摸得着的东西。先打印一块当月的底板，再每天打一座小塔，用得越多，塔越高。数字来自你自己电脑上的会话记录，不会读取聊天内容。

[搭一座你自己的城市](examples/token-city/README.md)

## 使用前看一眼

- **需要：** Python 3.10+ 和 [Bambu Studio](https://bambulab.com/zh/download/studio)，macOS、Windows、Linux 都行。
- **不用 API key：** 模型由你的 AI 自己写。在 Mac 上，绕着实物拍一段视频也能生成模型。
- **打印由你来点：** 这个 Skill 不能开始、暂停或修改打印。
- **隐私：** 只在你自己的网络里读取打印机。不用注册账号，也不收集数据。[详细说明](references/security.md)
- **擅长：** 功能零件和几何造型。逼真的人物和肖像，AI 目前还很难建好。
- **还在早期：** 拆支撑的判断是算出来的，还没用真实打印验证过。

<details>
<summary><b>支持的打印机（13 款）</b></summary>
<br>

| 系列 | 机型 |
|---|---|
| A | A1 Mini、A1、A2L |
| P | P1P、P1S、P2S |
| X | X1C、X1E、X2D |
| H | H2S、H2C、H2D、H2D Pro |

打印板尺寸、温度和 AMS 数量看[完整列表](references/model-specs.md)。

</details>

## 一起来做

不会写代码也能帮忙，这个项目最缺的是真实打印结果。

- **打一个，告诉我们结果**，尤其是支撑好不好拆。[反馈打印结果](https://github.com/heyixuan2/bambu-studio-ai/issues/new?template=print-result.yml)
- **加上你的打印机。** 目前还不支持 H3C 和 P3C。
- **挑一个小任务**，看 [good first issue](https://github.com/heyixuan2/bambu-studio-ai/labels/good%20first%20issue)，或先读[贡献指南](CONTRIBUTING.zh-CN.md)。

感谢[每一位贡献者](https://github.com/heyixuan2/bambu-studio-ai/graphs/contributors)。

[全部工具](docs/TOOLS.zh-CN.md) · [升级说明](docs/UPGRADING.zh-CN.md) · [旧版 v3](https://github.com/heyixuan2/bambu-studio-ai/tree/v3) · [路线图](docs/ROADMAP.md)

<sub>MIT 许可证，部分<a href="THIRD_PARTY_NOTICES.md">第三方文件</a>除外。TieGaier 的独立项目，并非由拓竹开发或提供支持。“Bambu Lab”和“Bambu Studio”是其权利人的商标。海报 © Bambu Lab。</sub>
