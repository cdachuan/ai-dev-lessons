# 写一个清理日期的工具
import pandas as pd


df = pd.read_csv(r"D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv", encoding="utf-8-sig")




def clean_monthly_trend(df, country=None):
    """
    默认排除退货单（InvoiceNo 以 C 开头）
    支持按国家过滤（可选参数）
    InvoiceDate 列缺失时返回错误信息
    返回 {"2010-12": 54321.0, ...}，key 是 "YYYY-MM" 字符串
    """
    work_df = df.copy()
    work_df["InvoiceDate"] = pd.to_datetime(work_df["InvoiceDate"], errors="coerce")

    # 1. 排除退货单
    if "InvoiceNo" not in work_df.columns:
        return {"错误": "InvoiceNo 列缺失"}
    if "Quantity" not in work_df.columns or "UnitPrice" not in work_df.columns:
        return {"错误": "Quantity 或 UnitPrice 列缺失"}
    if "InvoiceDate" not in work_df.columns:
        return {"错误": "InvoiceDate 列缺失"}
    if "Country" not in work_df.columns:
        return {"错误": "Country 列缺失"}
    work_df = work_df[~work_df["InvoiceNo"].str.startswith("C")]
    # 2. 过滤国家
    if country:
         work_df = work_df[work_df["Country"] == country]
    # 3. 按月求和：先把日期格式化成 "YYYY-MM" 字符串，作为分组键
    work_df["Revenue"] = work_df["Quantity"] * work_df["UnitPrice"]   # 每行的钱
    month = work_df["InvoiceDate"].dt.strftime("%Y-%m")               # 分组键
    s = work_df.groupby(month)["Revenue"].sum().sort_values(ascending=False)
    return {k: float(v) for k, v in s.items()}

print(clean_monthly_trend(df))
