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
    # 筛选正数收入行，仅保留id-月对去重
    # _d[_d.rev > 0]作用是筛选出所有有正收入的行
    # [["CustomerID", "month"]]作用是只保留客户ID和月份列
    # drop_duplicates()作用是去重，保留每个客户第一个有正收入的月份
    pos = _d[_d.rev > 0][["CustomerID", "month"]].drop_duplicates()

    # 这里是计算每个客户的首次购买月
    # groupby("CustomerID")["month"].min()作用是按客户ID分组，取每个客户的最小月份（首次购买月）
    # rename("cohort")作用是将结果重命名为cohort
    cohort = pos.groupby("CustomerID")["month"].min().rename("cohort")

    # 拼接cohort列到pos数据框，作为首次购买月
    t = pos.join(cohort, on="CustomerID")


    # 计算每个客户的首次购买月到当前月的月份差
    t["offset"] = t.apply(lambda r: (r["month"] - r["cohort"]).months, axis=1)

    # 计算每个cohort的客户数
    # value_counts()作用是统计每个cohort的客户数
    # sort_index()作用是按cohort排序
    sizes = cohort.value_counts().sort_index()

    # 这里的意思是计算每个cohort在M1/M2/M3的留存率
    # 计算每个cohort在M1/M2/M3的客户数
    # groupby("cohort")["CustomerID"].nunique()作用是按cohort分组，统计每个cohort在M1/M2/M3的客户数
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
# EXPECTED（独立复算固化值 —— 口径见上方各 calc_* 函数注释）
# ============================================================
EXPECTED = {
    "Q1_复购率%": 62.33,           # 4338客户中2704复购（≥2购买月）
    "Q1_总购买客户数": 4338,
    "Q1_复购客户数": 2704,
    "Q2_M1留存率%_整体": 21.5,     # 2010-12..2011-10 各cohort有效观测均值
    "Q3_2011-11环比%": 16.2,       # 最后一个完整月环比（2011-11 vs 2011-10）
    "Q3_月度GMV月数": 12,          # 2010-12..2011-11 共12个完整月
}


# ============================================================
# 对账：调 Agent 工具层，与 EXPECTED 比对 → PASS/FAIL
# ============================================================
CASES = [
    {
        "name": "Q1 复购率（工具=verify独立表达式 vs 固化EXPECTED）",
        "run": lambda: _check_repurchase(),
    },
    {
        "name": "Q2 M1留存整体（工具=verify独立表达式 vs 固化EXPECTED）",
        "run": lambda: _check_retention(),
    },
    {
        "name": "Q3 2011-11环比（工具=monthly_trend数据再算 vs 固化EXPECTED）",
        "run": lambda: _check_mom(),
    },
]


def _tool_verify(code: str) -> dict:
    """调 Agent 工具层 verify（独立进程语义：结果来自 tools.py 代码路径）。"""
    from agent.tools import verify
    return verify(claim="评估对账", independent_code=code)


def _close(a, b, tol=0.05):
    if a is None or b is None:
        return False
    return abs(float(a) - float(b)) <= tol


def _check_repurchase() -> tuple[bool, str]:
    # 工具路径：verify 只能 eval 表达式（赋值是语句会语法错误，且沙箱无内置函数），
    # 多步逻辑用嵌套 lambda 压成单表达式；口径与本文件一致
    r = _tool_verify(
        "(lambda m: (m >= 2).sum() / m.size * 100)"
        "(df.assign(m=df.InvoiceDate.dt.to_period('M'))[lambda t: t.revenue > 0]"
        ".groupby('CustomerID')['m'].nunique())"
    )
    if not r["ok"]:
        return False, f"工具报错: {r['error']}"
    got = r["data"]["独立复算"]
    ok = _close(got, EXPECTED["Q1_复购率%"], tol=0.5)
    return ok, f"工具={round(float(got),2)}% vs EXPECTED={EXPECTED['Q1_复购率%']}%"


def _check_retention() -> tuple[bool, str]:
    # 工具路径：M1整体留存压成单表达式（verify沙箱：eval只能算表达式、无内置函数）。
    # 思路：month列=购买月，cohort列用 groupby-transform('min') 直接求出（无需自join），
    # 剔除观测月==最大月（2011-12不完整）的行，M1=off==1 的cohort留存均值。
    code = (
        "(lambda p: (p[p.month < p.month.max()]"
        ".assign(off=lambda t: (t.month - t.cohort).apply(lambda x: x.n))"
        ".pipe(lambda t: (t[t.off == 1].groupby('cohort')['CustomerID'].nunique()"
        " / t.groupby('cohort')['CustomerID'].nunique() * 100).mean())))"
        "(df[df.revenue > 0][['CustomerID']]"
        ".assign(month=df.InvoiceDate.dt.to_period('M'))"
        ".drop_duplicates()"
        ".assign(cohort=lambda t: t.groupby('CustomerID')['month'].transform('min')))"
    )
    r = _tool_verify(code)
    if not r["ok"]:
        return False, f"工具报错: {r['error']}"
    got = r["data"]["独立复算"]
    ok = _close(got, EXPECTED["Q2_M1留存率%_整体"], tol=0.5)
    return ok, f"工具={round(float(got),2)}% vs EXPECTED={EXPECTED['Q2_M1留存率%_整体']}%"


def _check_mom() -> tuple[bool, str]:
    # 工具路径：monthly_trend 拿到工具层的月度序列，本地只做环比这最后一步换算
    from agent.tools import monthly_trend
    r = monthly_trend(metric="revenue")
    if not r["ok"]:
        return False, f"工具报错: {r['error']}"
    series = r["data"]["series"]  # 工具层口径（含2011-12）
    note = r["data"].get("note", "")
    ms = sorted(series.keys())
    prev, last = ms[-3], ms[-2]  # 2011-10, 2011-11（最后是不完整月2011-12）
    got = round((series[last] - series[prev]) / series[prev] * 100, 1)
    ok = _close(got, EXPECTED["Q3_2011-11环比%"], tol=0.3)
    detail = f"工具层环比={got}% vs EXPECTED={EXPECTED['Q3_2011-11环比%']}%"
    if note:
        detail += f"；工具标注: {note}"
    return ok, detail


def run_eval() -> bool:
    print("=" * 60)
    print("我的3个评估问题 - 对账（Agent工具层 vs 固化EXPECTED）")
    print("=" * 60)
    all_pass = True
    for c in CASES:
        print(f"\n[TEST] {c['name']}")
        try:
            ok, detail = c["run"]()
            print(f"  {'PASS' if ok else 'FAIL'} - {detail}")
            all_pass = all_pass and ok
        except Exception as e:
            print(f"  ERROR - {e}")
            all_pass = False
    print("\n" + "=" * 60)
    print(f"结果: {'全部PASS' if all_pass else '存在FAIL，需排查口径差异'}")
    print("=" * 60)
    return all_pass


if __name__ == "__main__":
    run_eval()
