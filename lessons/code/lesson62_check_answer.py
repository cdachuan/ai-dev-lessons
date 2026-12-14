# -*- coding: utf-8 -*-
"""验证：LassoCV 归零特征后，手动删列重跑 RidgeCV 的最优 alpha 是否改变"""
import pandas as pd, numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import RidgeCV

DATA = "D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv"
df = pd.read_csv(DATA, parse_dates=["InvoiceDate"])
df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]
df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]
df["amount"] = df["Quantity"] * df["UnitPrice"]
df["inv"] = df["InvoiceNo"].astype(str)
inv = df.groupby(["inv","CustomerID"]).agg(total=("amount","sum"), n_items=("StockCode","nunique"),
    qty=("Quantity","sum"), date=("InvoiceDate","first"), country=("Country","first")).reset_index()
inv["hour"]=inv["date"].dt.hour; inv["month"]=inv["date"].dt.month; inv["dow"]=inv["date"].dt.dayofweek
first = inv.sort_values("date").groupby("CustomerID").first()
y = df.groupby("CustomerID")["amount"].sum()
X = first[["total","n_items","qty","hour","month","dow"]].copy()
X["is_UK"] = (first["country"]=="United Kingdom").astype(int)
Xtr, Xtmp, ytr, ytmp = train_test_split(X, y, test_size=0.30, random_state=42)
Xva, Xte, yva, yte = train_test_split(Xtmp, ytmp, test_size=0.50, random_state=42)
alphas=[0.01,0.1,1,10,100,1000,10000,100000]

def fit(cols):
    s = StandardScaler().fit(Xtr[cols])
    m = RidgeCV(alphas=alphas).fit(s.transform(Xtr[cols]), ytr)
    return m.alpha_, m.score(s.transform(Xva[cols]), yva), m.score(s.transform(Xte[cols]), yte)

all7 = list(X.columns)
keep5 = [c for c in all7 if c not in ("hour","dow")]
print("全7特征 RidgeCV alpha=%s val=%.3f test=%.3f" % fit(all7))
print("去hour/dow后 alpha=%s val=%.3f test=%.3f" % fit(keep5))
