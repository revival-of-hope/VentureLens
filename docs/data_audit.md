# 数据可行性审计

冻结日：2026-12-02。Python 3.13.7。来源：[SEC Crowdfunding Offerings Data Sets](https://www.sec.gov/data-research/sec-markets-data/crowdfunding-offerings-data-sets)。

## 实际获取

请求范围：2019Q1–2026Q3。成功/缓存 ZIP：31。缺失季度：无。

实际公司财年 4971，独立公司 2809；schema 审计条目 93，详见 `artifacts/schema_audit.json`。字段缺列、额外列、编码、分隔符和空白数量保存在该文件；原 ZIP 不修改。合并核查见 `join_audit.json`，解析/异常/撤回见同目录审计表。

三表只读取必要原始列；source 保留年度申报、修订、撤回和终止记录。财务值为企业自行申报，存在结构化数据不表示经过审计。结构化金额暂按名义 USD，需结合原件核对；币种不明的原件核验不能声称已完成。

## 原件抽查

已抽查原始XML 5 家，其中营收、净利润、资产三项均匹配 5 家，XML财年与PERIOD匹配 5 家。完整币种及附件财务报表核验 0 家。附件TLS连接失败和无明确币种文本等实际限制见 `artifacts/filing_verification.json`；不能将XML字段一致称为财务审计，也不能由美元符号或美国地址推定币种。

## 版本与预测可行性

撤回无法确定对应 accession 时，保守排除相关公司财年，不将整家公司视为倒闭。同日版本无法确定先后者不进入向前预测。最新有效版用于描述，首次有效版用于 as-of 特征；未填充未来 prior 数据。相邻财年间隔 330–400 天；下一期末须晚于基线披露，标签披露须晚于基线。

模式：forward。闸门通过：True。完整理由与各任务 N、类别、参数数、时间界限：`artifacts/model_feasibility.json`。

## 数据体积与再利用

数据字节预算以 `python code/venturelens_cli.py verify` 重新计算，严格小于10,000,000 bytes，包含全部 data 文件。ZIP 不作为提交数据，也不以压缩体积替代该预算。

[SEC Webmaster FAQ](https://www.sec.gov/about/webmaster-frequently-asked-questions)说明政府创作内容及 EDGAR 公开申报内容可以访问和再利用。本项目只保留必要财务/标识字段，不发布签名、街道地址或附件；代码许可不覆盖第三方内容。2026-12-02核查。
