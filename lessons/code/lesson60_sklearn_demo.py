# -*- coding: utf-8 -*-
"""第60课真实实验：sklearn 统一世界观 fit/predict/transform + Pipeline"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, confusion_matrix

CSV = "D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv"

df = pd.read_csv(CSV, encoding="utf-8")
print("原始行数:", len(df))

# 清洗：取消单(InvoiceNo以C开头)剔除、数量与单价为正
df = df[~df["InvoiceNo"].astype(str).str.startswith("C")]
df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)].copy()
print("清洗后行数:", len(df))

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
df["month"] = df["InvoiceDate"].dt.month
df["hour"] = df["InvoiceDate"].dt.hour
df["dow"] = df["InvoiceDate"].dt.dayofweek
df["line_value"] = df["Quantity"] * df["UnitPrice"]

FEATURES = ["Quantity", "UnitPrice", "line_value", "month", "hour", "dow"]
X = df[FEATURES].to_numpy()
y = (df["Country"] == "United Kingdom").to_numpy().astype(int)
print("特征:", FEATURES)
print("正类(UK)占比: %.4f" % y.mean())

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y)
print("train:", X_train.shape[0], " test:", X_test.shape[0])

# --- 正确姿势：切分后整体 fit ---
pipe = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000))])
pipe.fit(X_train, y_train)
acc = pipe.score(X_test, y_test)
y_pred = pipe.predict(X_test)
print("Pipeline test accuracy: %.4f" % acc)
print("混淆矩阵 [[TN FP],[FN TP]] (0=非UK, 1=UK):")
print(confusion_matrix(y_test, y_pred, labels=[0, 1]))
print("测试集中 UK 行数:", int(y_test.sum()), "/", len(y_test))

# 基线：无脑全猜 UK
dummy = DummyClassifier(strategy="most_frequent")
dummy.fit(X_train, y_train)
print("Dummy(全猜多数类) accuracy: %.4f" % dummy.score(X_test, y_test))

# --- 错误姿势：在全部数据上 fit scaler 再切分（数据泄漏） ---
scaler_leak = StandardScaler().fit(X)          # 泄漏点：用了测试集的均值/方差
X2 = scaler_leak.transform(X)
X2_train, X2_test, y2_train, y2_test = train_test_split(
    X2, y, test_size=0.2, random_state=42, stratify=y)
clf2 = LogisticRegression(max_iter=1000).fit(X2_train, y2_train)
print("泄漏版(全量fit scaler) test accuracy: %.4f" % clf2.score(X2_test, y2_test))

# 逻辑回归系数（标准化后，看哪个特征有用）
print("系数:", dict(zip(FEATURES, np.round(pipe.named_steps["clf"].coef_[0], 3))))

# 无监督侧演示：KMeans fit_predict（不加进课文数字也行，先看看）
from sklearn.cluster import KMeans
km = KMeans(n_clusters=3, random_state=42, n_init=10)
sub = df[FEATURES].sample(5000, random_state=42)
lab = km.fit_predict(StandardScaler().fit_transform(sub))
print("KMeans 簇分布:", np.bincount(lab))
