# -*- coding: utf-8 -*-
"""我的3个评估问题：复购/留存/同环比。

标准答案用独立代码路径计算（不复用 agent/tools.py 的任何函数），
用于验证 Agent 工具层输出的正确性。

运行: C:/Users/C1838/AppData/Local/Programs/Python/Python311/python.exe tests/eval_user.py
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DATA_FILE = Path("D:/学习/ai-dev/data/ecommerce/online_retail_2010_2011.csv")

# ============================================================
# 独立加载数据 + 清洗（自己写一遍，口径在注释里拍板）
# ============================================================
_raw = pd.read_csv(DATA_FILE, parse_dates=["InvoiceDate"])

# 口径拍板：
# - CustomerID 非空（无主订单无法归因客户，剔除）
# - UnitPrice > 0（赠品/坏数据剔除）
# - 退货（C开头发票 或 Quantity<0）保留但记负收入 → 收入一律按净额口径
_d = _raw[_raw.CustomerID.notna() & (_raw.UnitPrice > 0)].copy()
_d["CustomerID"] = _d.CustomerID.astype(int)
_d["rev"] = _d.Quantity * _d.UnitPrice
_d.loc[_d.InvoiceNo.astype(str).str.startswith("C") | (_d.Quantity < 0), "rev"] = (
    _d.loc[_d.InvoiceNo.astype(str).str.startswith("C") | (_d.Quantity < 0), "rev"].abs() * -1
)
_d["month"] = _d.InvoiceDate.dt.to_period("M")

# 数据边界：2011-12 只到9号，不完整月份，涉及月度对比的题一律剔除
DATA_END = _d.InvoiceDate.max()
FULL_MONTHS = _d.month.unique()[:-1] if (DATA_END.month == 12 and DATA_END.day < 28) else _d.month.unique()
FULL_MONTHS = set(FULL_MONTHS)
_full = _d[_d.month.isin(FULL_MONTHS)]


# ============================================================
# Q1 复购：≥2个购买月的客户占比
# 口径：购买月 = 该客户当月有正收入行（纯退货月不算购买月）
# ============================================================
def calc_repurchase():
    pos = _d[_d.rev > 0]
    months_per_cust = pos.groupby("CustomerID")["month"].nunique()
    total = months_per_cust.shape[0]
    rep = int((months_per_cust >= 2).sum())
    return {"总购买客户数": int(total), "复购客户数": rep, "复购率%": round(rep / total * 100, 2)}


# ============================================================
# Q2 留存：按首次购买月分 cohort，M1/M2/M3 留存率
# 口径：cohort月 = 该客户首个有正收入的月份；
#       月份-客户对去重（只看"当月有没有买"，不看订单数）；
#       观测月若不在完整月份集合内 → 不可观测，记 None 不参与统计
# ============================================================
def calc_retention():
    pos = _d[_d.rev > 0][["CustomerID", "month"]].drop_duplicates()
    cohort = pos.groupby("CustomerID")["month"].min().rename("cohort")
    t = pos.join(cohort, on="CustomerID")
    t["offset"] = t.apply(lambda r: (r["month"] - r["cohort"]).n, axis=1)

    sizes = cohort.value_counts().sort_index()

    ret = {}
    for off in (1, 2, 3):
        active = t[t.offset == off].groupby("cohort")["CustomerID"].nunique()
        row = {}
        for c, n in sizes.items():
            obs_month = c + off
            if obs_month in FULL_MONTHS:
                row[str(c)] = round(active.get(c, 0) / n * 100, 1)
            else:
                row[str(c)] = None  # 不可观测
        ret[f"M{off}留存率%"] = row
    return {"cohort规模": {str(k): int(v) for k, v in sizes.items()}, **ret}


# ============================================================
# Q3 同环比：月度GMV净额，环比/同比
# 口径：GMV = rev净额求和；2011-12 不完整剔除；
#       同比不可算：数据自2010-12起，无完整上年同月
# ============================================================
def calc_mom_yoy():
    gmv = _full.groupby("month")["rev"].sum()
    mom = {}
    prev = None
    for m, v in gmv.items():
        if prev is not None and prev != 0:
            mom[str(m)] = round((v - prev) / prev * 100, 1)
        prev = v
    return {
        "月度GMV净额": {str(k): round(v, 2) for k, v in gmv.items()},
        "环比%": mom,
        "同比": "不可算：数据自2010-12起，无完整上年同月；2011-12环比亦不可算（当月不完整已剔除）",
    }


# ============================================================
# EXPECTED 固化区（独立算完后写死，Agent工具结果与此对账）
# ============================================================
EXPECTED = {
    "复购": None,          # 跑完按输出填
    "M1留存率%_整体": None,  # 跑完按输出填（各cohort有效观测均值）
    "2011-11环比%": None,   # 跑完按输出填（最后一个完整月的环比）
}


def fill_expected():
    r1 = calc_repurchase()
    r2 = calc_retention()
    r3 = calc_mom_yoy()
    m1_valid = [v for v in r2["M1留存率%"].values() if v is not None]
    return r1, r2, r3, round(sum(m1_valid) / len(m1_valid), 1)


if __name__ == "__main__":
    print("=" * 60)
    print("我的3个评估问题 - 独立复算（EXPECTED 生成依据）")
    print("=" * 60)

    r1, r2, r3, m1_overall = fill_expected()

    print("\n[Q1] 复购（≥2个购买月客户占比）")
    print(f"  {r1}")

    print("\n[Q2] 留存（cohort = 首次购买月，M1/M2/M3）")
    print(f"  cohort规模: {r2['cohort规模']}")
    for k in ("M1留存率%", "M2留存率%", "M3留存率%"):
        print(f"  {k}: {r2[k]}")
    print(f"  M1整体(有效cohort均值): {m1_overall}%")

    print("\n[Q3] 同环比（GMV净额，剔除不完整月）")
    print(f"  月度GMV: {r3['月度GMV净额']}")
    print(f"  环比%: {r3['环比%']}")
    print(f"  同比: {r3['同比']}")

    print("\n" + "=" * 60)
    print("下一步：把工具层(agent/tools.py)的输出与上面数字对账，")
    print("对上后把数字写死进 EXPECTED，此文件即为正式评估集。")
