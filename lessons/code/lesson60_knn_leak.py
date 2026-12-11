# -*- coding: utf-8 -*-
"""补充实验：KNN 泄漏差异 + 分类报告，全部真实跑通"""
import pandas as pd, numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, recall_score
from sklearn.pipeline import Pipeline

CSV = "D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv"
df = pd.read_csv(CSV, encoding="utf-8")
df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]
df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)].copy()
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
df["month"] = df["InvoiceDate"].dt.month
df["hour"] = df["InvoiceDate"].dt.hour
df["dow"] = df["InvoiceDate"].dt.dayofweek
df["line_value"] = df["Quantity"] * df["UnitPrice"]

FEATURES = ["Quantity", "UnitPrice", "line_value", "month", "hour", "dow"]
X = df[FEATURES].to_numpy()
y = (df["Country"] == "United Kingdom").to_numpy().astype(int)

# 子采样 20k 加速 KNN
rng = np.random.RandomState(42)
idx = rng.choice(len(X), 20000, replace=False)
Xs, ys = X[idx], y[idx]
Xtr, Xte, ytr, yte = train_test_split(Xs, ys, test_size=0.2, random_state=42, stratify=ys)

# 正确：scaler 只在训练集 fit
sc = StandardScaler().fit(Xtr)
Xtr_s, Xte_s = sc.transform(Xtr), sc.transform(Xte)
knn_ok = KNeighborsClassifier(n_neighbors=5).fit(Xtr_s, ytr)
print("KNN 正确版(训练集fit) acc: %.4f  非UK召回: %.4f" %
      (knn_ok.score(Xte_s, yte), recall_score(yte, knn_ok.predict(Xte_s), pos_label=0)))

# 泄漏：scaler 在全量数据上 fit 后再切分
sc_leak = StandardScaler().fit(Xs)
Xs2 = sc_leak.transform(Xs)
X2tr, X2te, y2tr, y2te = train_test_split(Xs2, ys, test_size=0.2, random_state=42, stratify=ys)
knn_leak = KNeighborsClassifier(n_neighbors=5).fit(X2tr, y2tr)
print("KNN 泄漏版(全量fit)   acc: %.4f  非UK召回: %.4f" %
      (knn_leak.score(X2te, y2te), recall_score(y2te, knn_leak.predict(X2te), pos_label=0)))

# 全量数据的分类报告（逻辑回归版，正式课文数字）
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
pipe = Pipeline([("s", StandardScaler()), ("c", LogisticRegression(max_iter=1000))])
pipe.fit(X_train, y_train)
print(classification_report(y_test, pipe.predict(X_test), target_names=["非UK", "UK"], digits=4))
