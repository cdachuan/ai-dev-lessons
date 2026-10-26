# -*- coding: utf-8 -*-
"""我的3个评估问题：复购/留存/同环比。

设计逻辑：
  calc 函数 = 命题人（独立代码路径算标准答案，不复用 agent/tools.py）
  EXPECTED  = 固化的标准答案（写死的数字）
  断言      = calc 复算必须等于 EXPECTED（防手抄漂移/口径漂移）
  verify    = Agent 运行时的卡口（Agent 自己写核验公式防抽风），不属于本文件；
              这里只留一行冒烟测试确认工具没坏。

注意：EXPECTED 的 Q2 口径是"总÷总"（总M1存活数 ÷ 总新客数），
     不用各cohort比率的等权平均（小cohort波动被放大）。
     有效cohort = 2011-01..2011-10（剔除起点月假新客 + 终点月不可观测）。

运行: C:/Users/C1838/AppData/Local/Programs/Python/Python311/python.exe tests/eval_user.py
"""
import sys
from pathlib import Path

import pandas as pd

DATA_FILE = Path("D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv")

# ============================================================
# 独立加载数据 + 清洗（口径拍板）
# - CustomerID 非空（无主订单无法归因客户）
# - UnitPrice > 0（赠品/坏数据剔除）
# - 退货（C开头发票 或 Quantity<0）保留但记负收入 → 收入一律净额口径
# ============================================================
_raw = pd.read_csv(DATA_FILE, parse_dates=["InvoiceDate"])
_d = _raw[_raw.CustomerID.notna() & (_raw.UnitPrice > 0)].copy()
_d["CustomerID"] = _d.CustomerID.astype(int)
_d["rev"] = _d.Quantity * _d.UnitPrice
_d.loc[_d.InvoiceNo.astype(str).str.startswith("C") | (_d.Quantity < 0), "rev"] = (
    _d.loc[_d.InvoiceNo.astype(str).str.startswith("C") | (_d.Quantity < 0), "rev"].abs() * -1
)
_d["month"] = _d.InvoiceDate.dt.to_period("M")

# 留存公共底座（三步：先cohort锚 → 再offset窗 → 过滤 → 除法）
# 只保留到 2011-11（2011-12 不完整）
_pos = _d[_d.rev > 0]
_p = _pos[["CustomerID"]].assign(month=_pos.InvoiceDate.dt.to_period("M")).drop_duplicates()
_p["cohort"] = _p.groupby("CustomerID")["month"].transform("min")
_p = _p[_p.month <= pd.Period("2011-11")]
_p["off"] = (_p.month - _p.cohort).apply(lambda x: x.n)

# 有效cohort：首购月≥2011-01（剔起点月假新客）且 M1观测月≤2011-11（剔终点月不可观测）
_VALID = [c for c in sorted(_p.cohort.unique())
          if c >= pd.Period("2011-01") and c + 1 <= pd.Period("2011-11")]
_PV = _p[_p.cohort.isin(_VALID)]


# ============================================================
# Q1 复购率：≥2个购买月的客户占比
# 口径：购买月 = 该客户当月有正收入行（纯退货月不算购买月）
# ============================================================
def calc_repurchase():
    months_per_cust = _pos.groupby("CustomerID")["month"].nunique()
    total = int(months_per_cust.shape[0])
    rep = int((months_per_cust >= 2).sum())
    return {"复购客户数": rep, "总购买客户数": total, "复购率%": round(rep / total * 100, 2)}


# ============================================================
# Q2 M1留存率：某月新客中隔一个月还回来的 ÷ 该月新客数（总÷总）
# ============================================================
def calc_retention():
    n_new = _PV[_PV.off == 0]["CustomerID"].nunique()   # 总新客 = 出现在自己首购月的客户数
    n_m1 = _PV[_PV.off == 1]["CustomerID"].nunique()    # 总M1存活 = 隔一月还回来的客户数
    return {"新客总数": n_new, "M1存活总数": n_m1, "M1留存率%_整体": round(n_m1 / n_new * 100, 1)}


# ============================================================
# Q3 2011-11环比：GMV净额，2011-11 vs 2011-10
# 口径：GMV = rev净额求和；同比不可算（数据自2010-12起，无完整上年同月）
# ============================================================
def calc_mom():
    gmv = _d[_d.month <= pd.Period("2011-11")].groupby("month")["rev"].sum()
    prev = gmv[pd.Period("2011-10")]
    last = gmv[pd.Period("2011-11")]
    return {"2011-10GMV": round(prev, 2), "2011-11GMV": round(last, 2),
            "2011-11环比%": round((last - prev) / prev * 100, 1)}


# ============================================================
# EXPECTED（固化标准答案）
# ============================================================
EXPECTED = {
    "Q1_复购率%": 62.33,
    "Q1_总购买客户数": 4338,
    "Q1_复购客户数": 2704,
    "Q2_新客总数": 3089,
    "Q2_M1存活总数": 616,
    "Q2_M1留存率%_整体": 19.9,
    "Q3_2011-11环比%": 16.2,
}


def run_eval() -> bool:
    print("=" * 60)
    print("我的3个评估问题 - calc复算 vs 固化EXPECTED")
    print("=" * 60)

    r1 = calc_repurchase()
    r2 = calc_retention()
    r3 = calc_mom()

    checks = [
        ("Q1 复购率",   r1["复购率%"],        EXPECTED["Q1_复购率%"]),
        ("Q1 总客户数", r1["总购买客户数"],    EXPECTED["Q1_总购买客户数"]),
        ("Q1 复购客户", r1["复购客户数"],      EXPECTED["Q1_复购客户数"]),
        ("Q2 新客总数", r2["新客总数"],        EXPECTED["Q2_新客总数"]),
        ("Q2 M1存活",   r2["M1存活总数"],      EXPECTED["Q2_M1存活总数"]),
        ("Q2 M1留存率", r2["M1留存率%_整体"],  EXPECTED["Q2_M1留存率%_整体"]),
        ("Q3 2011-11环比", r3["2011-11环比%"], EXPECTED["Q3_2011-11环比%"]),
    ]

    all_pass = True
    for name, got, want in checks:
        ok = got == want
        all_pass = all_pass and ok
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}: calc={got} vs EXPECTED={want}")

    # verify 冒烟：确认工具层 verify 没坏（它是 Agent 运行时的卡口，不属于对账）
    print("\n[SMOKE] verify工具可用性...", end=" ")
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from agent.tools import verify
        sv = verify(claim="冒烟", independent_code="df['CustomerID'].nunique()")
        print("OK" if sv["ok"] else f"FAIL - {sv.get('error')}")
        all_pass = all_pass and sv["ok"]
    except Exception as e:
        print(f"FAIL - {e}")
        all_pass = False

    print("\n" + "=" * 60)
    print(f"结果: {'全部PASS' if all_pass else '存在FAIL，需排查口径差异'}")
    print("=" * 60)
    return all_pass


if __name__ == "__main__":
    run_eval()
