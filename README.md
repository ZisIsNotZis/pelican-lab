# Pelican Lab · 最少几个词能让一幅画更好？

**目前通过独立双对照的最短表达是 `Be meticulous`，不带句号。** 在本地 Qwen 的 none 配置下，系统要求 `Return only SVG.`，用户消息写成两行。

```text
Be meticulous
Draw a pelican riding a bicycle.
```

含换行只多 3 个输入 token。13 个新种子中，按交换位置后的平均盲评分，短版赢原题 12 次，赢等长中性句 10 次。它也平均多生成约 1980 token。与带句号版直接对比，短版 6 胜 7 负。证据支持省下一个输入 token，无法证明删掉句号改善画质。

[下载离线图册](pelicans.zip)，完整解压后打开 index.html。选择第十二轮，先看 52107 的辐条、踏板和嘴里的小鱼，再看 51607 那条悬空的虚线。第十一轮 41403 则能看到评委漏掉的两条腿。

[压缩复验](TWELFTH.md) · [语言与模板分析](LANGUAGE.md) · [结构盲核](STRUCTURE.md) · [近义词复验](ELEVENTH.md) · [早期图册](third.zip)

## 其他任务能否复现？

[跨任务研究](THEORY.md)考察了不同提示对推理量、内容和交付的影响。它没有证明上述三 token 短句能跨任务稳定提高质量。

下载[离线图册](transfer.zip)，完整解压后打开 dashboard.html。先看第七轮的字母排列和梯形图着色。一题在提高上限后修好，另一题继续出错。往下可以对照加粗标记、原始数字和错误候选。选择“五域与绘画”查看早期各组原文，再进入鹈鹕图册。8009 组适合看脚踏与车轮，8419 组能看到原题反胜。

|问题|结果与证据|
|---|---|
|短句能让作品更精细吗？|[固定绘画题](THIRD.md)上，8192 上限下 Be meticulous. 对原题赢 12/13，对等长无关句赢 13/13。评委与画图模型同源。|
|收益能迁移吗？|[五域验证](FOURTH.md)的长版两轮各多过 5/30，去围栏后两轮都持平。[对象新题](FIFTH.md)中自查未过门槛。|
|自查会改坏正确答案吗？|[候选筛查](SIXTH.md)同时观察到修复与误改。[独立预算检验](SEVENTH.md)未重现预期的大幅改善。|
|模型会跟随输入的排版吗？|[两批标签实验](FORMAT.md)观察到加粗行为变化，但具体标签的差异未通过独立复验。|
|近义词能替代吗？|[筛查](DESIGN10.md)中 Be thorough. 六次全胜，[独立复验](ELEVENTH.md)对原题只赢 8/13。Be careful. 对等长中性句只赢 5/13。|

## 值得复用的短句

带句号版 `Be meticulous.` 曾在第三轮通过双对照，第十二轮只赢原题 8/13。两个版本都需要留足空间让模型交出完整作品。

必须直接返回数字数组时，下面这段提示在十道独立算题上把原样交对从 3 份提高到 9 份。能从正文找到正确数组的两组各有 9 份。只把它当作这个接口上的局部结果。

> Take ownership of the result. Before delivering, privately challenge your first attempt, identify the most consequential defect, and correct it.

以上均在用户消息开头添加，末尾换行。其他工作尚无证据支持统一加一段自查。适用边界、负例和成本见各轮报告。

[复核与数据入口](HANDOFF.md) · [研究目标与验收](AGENTS.md)
