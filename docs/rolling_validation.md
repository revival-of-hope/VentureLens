# 滚动时间验证

测试窗取基线年报披露自然年 y。验证窗从 y−2 年元旦起至测试前，训练使用更早披露。训练和验证的标签必须分别严格早于验证和测试起点，同日也剔除。只评价冻结日前已观察的前瞻配对。

各折重新拟合标准化参数和模型，分类仅用当折验证集选 C 和阈值。剔除数按时间规则计算，训练、验证和测试数为任务完整案例。早期小样本窗口仍列出，未计算分数。与主测试有重叠，不作为独立外部验证。

|任务|基线年|训练|验证|测试|时间剔除|状态或原因|
|---|---:|---:|---:|---:|---:|---|
|regression|2022|0|143|270|301|训练样本/参数预算不足|
|classification|2022|0|143|270|301|训练样本/参数预算不足、train少数类<40、validation少数类<20|
|regression|2023|99|188|247|427|训练样本/参数预算不足|
|classification|2023|100|188|247|427|训练样本/参数预算不足、train少数类<40|
|regression|2024|243|259|201|459|通过|
|classification|2024|244|259|201|459|train少数类<40|
|regression|2025|434|233|206|497|通过|
|classification|2025|435|233|206|497|通过|

## 留出窗口表现

|基线年|任务|方法|指标|值|
|---|---|---|---|---:|
|2024|regression|model|log_r2|0.61583|
|2024|regression|model|usd_mae|1,184,058.57614|
|2024|regression|baseline|log_r2|0.53885|
|2024|regression|baseline|usd_mae|812,277.83846|
|2025|regression|model|log_r2|0.77022|
|2025|regression|model|usd_mae|1,413,047.82715|
|2025|regression|baseline|log_r2|0.74770|
|2025|regression|baseline|usd_mae|1,099,667.24218|
|2025|classification|model|roc_auc|0.71881|
|2025|classification|model|brier|0.09721|
|2025|classification|baseline|roc_auc|0.50000|
|2025|classification|baseline|brier|0.11453|
|2025|classification|current_state_rule|roc_auc|0.67856|
|2025|classification|current_state_rule|brier|0.12136|
