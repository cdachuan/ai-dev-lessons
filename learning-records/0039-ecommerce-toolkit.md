# 0039 电商数据工具箱（学习记录）

- 状态：done（2026-10-07 用户确认）
- 小测：答A错，正解B——exclude_returns=True 是执行"排除"动作，参数名是动作指令
- 动手任务：clean_monthly_trend 完成于 lessons/code/ecommerce_toolkit/my_tool.py，经独立复算验证一致
  - 结果：2011-11 峰值150.9万；2011-12 骤降63.8万系数据截断（只到12/9），不能下暴跌结论
- 过程踩坑（教学价值）：
  1. 未看真实数据就写校验——脑补 TotalPrice 列，真实数据是 Quantity×UnitPrice 需现场算 Revenue
  2. .dt 用于字符串列报 AttributeError——CSV读入日期是object，需 pd.to_datetime(errors="coerce")
  3. groupby(month)["Quantity"] * work_df["UnitPrice"] 报 (13,2) 形状错——分组对象不能与列相乘，须先造 Revenue 列再 groupby 求和
  4. 脚本/模块混淆：工具文件顶层 read_csv + 调用（待用户自行清理第5、38行）
- 关键认知：docstring 是给 Agent 看的决策依据；参数名是动作指令；校验要对真实数据写；静默过滤(s[s>0])是口径陷阱
