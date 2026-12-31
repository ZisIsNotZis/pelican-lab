# Pelican Lab · The Very Serious Pelican Society

**Prompt Leverage · Minimum Prompt, Maximum Craftsmanship.**

一句话能让 Qwen 更认真地完成工作吗？我们从同一道鹈鹕骑车绘画题出发，再比较计算、规划、证据综合、SQL 和写作。既看交付是否可用，也记录输入、推理、输出和失败的成本。

[实验背景](AGENTS.md) · [跨任务报告](FOURTH.md) · [跨任务设计](TRANSFER.md) · [接管与验证](HANDOFF.md)

## 先看成果

- 下载 [完整离线图册](transfer.zip)，解压后打开 transfer.html。可切换到绘画对照。8009 组可以比较车轮与脚踏，8419 组能看到原题反胜。图册包含前两轮的对照资料。另见[绘画结论](THIRD.md)。
- 在 30 道工作题中，`Be meticulous.` 与原题各通过 18 道。完整通用自查过了 23 道，消耗也更高。去掉外层 Markdown 代码块后，原题同样过了 23 道。
- 10 道新算题上，26 个 token 的自查提示让可直接解析且正确的交付从 3 份升到 9 份。只看能否找到正确数组，两组都是 9 份。这说明交付格式值得单独测量。

换种子后长版仍比原题多过 5 题，只有 3 题连续获益。去围栏后两组各过 24 题。长版每次成功交付贵 38%，两轮都未达到默认采用门槛。

[去敏数据](checkpoint.zip) 包含 310 份跨任务回执和追加绘画对照。按 [复核步骤](HANDOFF.md) 可离线重算并重建图册。
