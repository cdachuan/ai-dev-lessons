# -*- coding: utf-8 -*-
"""0063 逻辑回归：客户流失第一版（RFM 三特征），实跑真实数字。

前瞻式口径，避免把答案印进特征：
- 观察日 T0 = 数据末日前 90 天
- 特征 R/F/M 只用 T0 之前的购买计算
- 标签 = T0 之后 90 天窗口内无任何购买 = 流失
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score

CSV = "D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv"

# ---------- 1. 清洗（同 58/60 课口径） ----------
df = pd.read_csv(CSV, parse_dates=["InvoiceDate"], encoding="utf-8")
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]
df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]
df["amount"] = df["Quantity"] * df["UnitPrice"]
df["inv"] = df["InvoiceNo"].astype(str)
d = df[df["CustomerID"].notna()].copy()

snap = d["InvoiceDate"].max()          # 数据末日
T0 = snap - pd.Timedelta(days=90)      # 观察日
print("快照日:", snap.date(), "观察日 T0:", T0.date())

# ---------- 2. 特征只用 T0 之前，标签看 T0 之后 90 天 ----------
past = d[d["InvoiceDate"] < T0]
last_past = past.groupby("CustomerID")["InvoiceDate"].max()
freq = past.groupby("CustomerID")["inv"].nunique()
monet = past.groupby("CustomerID")["amount"].sum()

cust = pd.DataFrame({
    "recency_days": (T0 - last_past).dt.days,   # 观察日距上次购买的天数
    "frequency": freq,
    "monetary": monet,
}).dropna()

# 口径写死：观察日后 90 天窗口内无任何购买 = 流失
future_last = d[d["InvoiceDate"] > T0].groupby("CustomerID")["InvoiceDate"].max()
cust["churn"] = future_last.reindex(cust.index).isna().astype(int)
print("客户数(T0前买过):", len(cust), "流失率: %.4f" % cust["churn"].mean())

# ---------- 3. 切分 + 训练（先切分再 fit，纪律照旧） ----------
X = cust[["recency_days", "frequency", "monetary"]]
y = cust["churn"]
Xtr, Xte, ytr, yte = train_test_split(
    X, y, test_size=0.30, random_state=42, stratify=y)
print("训练/测试:", len(Xtr), len(Xte))

m = LogisticRegression(max_iter=2000).fit(Xtr, ytr)
p = m.predict_proba(Xte)[:, 1]
print("测试集准确率@0.5: %.4f" % ((p >= 0.5) == yte).mean())
print("测试集 AUC: %.4f" % roc_auc_score(yte, p))

# ---------- 4. 系数解读 ----------
print("截距 =", round(float(m.intercept_[0]), 4))
for name, b, e in zip(X.columns, m.coef_[0], np.exp(m.coef_[0])):
    print("raw %-12s beta=%+.4f  exp(beta)=%.4f" % (name, b, e))

sc = StandardScaler().fit(Xtr)          # 只在训练集 fit
Xtr_s, Xte_s = sc.transform(Xtr), sc.transform(Xte)
ms = LogisticRegression(max_iter=2000).fit(Xtr_s, ytr)
for name, b, e in zip(X.columns, ms.coef_[0], np.exp(ms.coef_[0])):
    print("std %-12s beta=%+.4f  exp(beta)=%.4f" % (name, b, e))

# ---------- 5. 阈值实验：0.3 / 0.5 / 0.7 ----------
print("\n阈值  预测流失数  召回率    误报率    准确率")
for t in (0.3, 0.5, 0.7):
    pred = (p >= t).astype(int)
    tp = int(((pred == 1) & (yte == 1)).sum())
    fp = int(((pred == 1) & (yte == 0)).sum())
    fn = int(((pred == 0) & (yte == 1)).sum())
    tn = int(((pred == 0) & (yte == 0)).sum())
    print("%.1f   %8d   %.4f   %.4f   %.4f"
          % (t, int(pred.sum()), tp / (tp + fn), fp / (fp + tn),
             (pred == yte).mean()))
