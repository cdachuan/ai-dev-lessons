# -*- coding: utf-8 -*-
"""第0062课：正则化 Ridge/Lasso 真实实验
任务：用首单信息回归预测客户全年消费总额（接61课同一数据集与任务）
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression, RidgeCV, LassoCV

DATA = "D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv"

df = pd.read_csv(DATA, parse_dates=["InvoiceDate"])
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]
df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]
df["amount"] = df["Quantity"] * df["UnitPrice"]
df["inv"] = df["InvoiceNo"].astype(str)

# 订单级
inv = df.groupby(["inv", "CustomerID"]).agg(
    total=("amount", "sum"), n_items=("StockCode", "nunique"),
    qty=("Quantity", "sum"), date=("InvoiceDate", "first"),
    country=("Country", "first")).reset_index()
inv["hour"] = inv["date"].dt.hour
inv["month"] = inv["date"].dt.month
inv["dow"] = inv["date"].dt.dayofweek

first = inv.sort_values("date").groupby("CustomerID").first()
y = df.groupby("CustomerID")["amount"].sum()  # 全年消费总额（回归目标）
X = first[["total", "n_items", "qty", "hour", "month", "dow"]].copy()
X["is_UK"] = (first["country"] == "United Kingdom").astype(int)

X = X.sort_index()
y = y.sort_index()
print("客户数:", len(X), " 目标y均值: %.1f 中位数: %.1f" % (y.mean(), y.median()))

Xtr, Xtmp, ytr, ytmp = train_test_split(X, y, test_size=0.30, random_state=42)
Xva, Xte, yva, yte = train_test_split(Xtmp, ytmp, test_size=0.50, random_state=42)
print("训练/验证/测试:", len(Xtr), len(Xva), len(Xte))

scaler = StandardScaler().fit(Xtr)
Xtr_s = scaler.transform(Xtr)
Xva_s = scaler.transform(Xva)
Xte_s = scaler.transform(Xte)
feats = list(X.columns)

def r2(m, X_, y_):
    return m.score(X_, y_)

# 1) 无正则基线
lr = LinearRegression().fit(Xtr_s, ytr)
print("\n[无正则 LinearRegression]")
print("R2 train=%.3f val=%.3f test=%.3f" % (r2(lr, Xtr_s, ytr), r2(lr, Xva_s, yva), r2(lr, Xte_s, yte)))
print("系数:", {f: round(c, 2) for f, c in zip(feats, lr.coef_)})
print("最大|系数|: %.1f" % np.abs(lr.coef_).max())

# 2) Ridge：不同 alpha 下系数怎么缩
print("\n[Ridge 系数随 alpha 变化]")
for a in [0.01, 1, 100, 10000, 1e6]:
    from sklearn.linear_model import Ridge
    m = Ridge(alpha=a).fit(Xtr_s, ytr)
    print("alpha=%-8g testR2=%.3f 最大|系数|=%7.1f  coef_total=%7.1f" % (
        a, r2(m, Xte_s, yte), np.abs(m.coef_).max(), m.coef_[0]))

# RidgeCV 自动选 alpha
ridge_cv = RidgeCV(alphas=[0.01, 0.1, 1, 10, 100, 1000, 10000, 100000]).fit(Xtr_s, ytr)
print("\nRidgeCV 最优 alpha =", ridge_cv.alpha_)
print("R2 train=%.3f val=%.3f test=%.3f" % (r2(ridge_cv, Xtr_s, ytr), r2(ridge_cv, Xva_s, yva), r2(ridge_cv, Xte_s, yte)))
print("系数:", {f: round(c, 2) for f, c in zip(feats, ridge_cv.coef_)})

# 3) Lasso：压到0的特征
print("\n[LassoCV]")
alphas_grid = np.logspace(-2, 4, 40)
lasso_cv = LassoCV(alphas=alphas_grid, max_iter=50000, random_state=42).fit(Xtr_s, ytr)
print("LassoCV 最优 alpha =", round(lasso_cv.alpha_, 4))
print("R2 train=%.3f val=%.3f test=%.3f" % (r2(lasso_cv, Xtr_s, ytr), r2(lasso_cv, Xva_s, yva), r2(lasso_cv, Xte_s, yte)))
print("系数:", {f: round(c, 2) for f, c in zip(feats, lasso_cv.coef_)})
zero_feats = [f for f, c in zip(feats, lasso_cv.coef_) if c == 0.0]
print("被压到0的特征:", zero_feats)

# 不同 alpha 下 Lasso 稀疏化过程
print("\n[Lasso 稀疏化随 alpha]")
from sklearn.linear_model import Lasso
for a in [0.01, 1, 100, 1000]:
    m = Lasso(alpha=a, max_iter=50000).fit(Xtr_s, ytr)
    nz = [f for f, c in zip(feats, m.coef_) if c != 0.0]
    print("alpha=%-6g 非零特征数=%d testR2=%.3f 非零: %s" % (a, len(nz), r2(m, Xte_s, yte), nz))

# 4) 手动用验证集选 alpha（教学版）
print("\n[验证集选alpha]")
best = (None, -9e9)
for a in alphas_grid:
    m = Lasso(alpha=a, max_iter=50000).fit(Xtr_s, ytr)
    v = r2(m, Xva_s, yva)
    if v > best[1]:
        best = (a, v)
print("验证集最优 alpha=%s valR2=%.3f" % (round(best[0], 4), best[1]))
m = Lasso(alpha=best[0], max_iter=50000).fit(Xtr_s, ytr)
print("对应 testR2=%.3f" % r2(m, Xte_s, yte))
