# 自己算一遍复购率
import pandas as pd
import numpy as np


"""
计算复购率
输入：DataFrame df
输出：复购率 repeat_rate
"""

# 读取数据
df = pd.read_csv(r"D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv", encoding="utf-8-sig")
# 字典{
#  "InvoiceNo": "订单号",
#  "StockCode": "商品编码", 
#  "Description": "商品描述", 
#  "Quantity": "数量", 
#  "InvoiceDate": "订单日期", 
#  "UnitPrice": "单价", 
#  "CustomerID": "客户ID", 
#  "Country": "国家"}   

# 1. 排除退货单
df = df[~df["InvoiceNo"].str.startswith("C")]

# 2.计算总客户数
total_customers = df["CustomerID"].nunique()
print(f"总客户数: {total_customers}")

# 3.根据客户ID分组，计算每个客户的订单数量
df_group = df.groupby("CustomerID")["InvoiceNo"].nunique()

# 4.计算复购客户数
repeat_customers = df_group[df_group > 1].count()
print(f"复购客户数: {repeat_customers}")

# 4.计算复购率
repeat_rate = repeat_customers/total_customers*100
print(f"复购率: {repeat_rate:.2f}%")

pairs = df.drop_duplicates(subset=["CustomerID", "InvoiceNo"])
opc = pairs.groupby("CustomerID").count()["InvoiceNo"]
print(len(opc), (opc >= 2).sum(), f"{(opc >= 2).mean()*100:.2f}%")
