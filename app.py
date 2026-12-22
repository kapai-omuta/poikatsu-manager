
import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
TASKS = DATA / "tasks.csv"
TRANSACTIONS = DATA / "transactions.csv"

st.set_page_config(
    page_title="POIKATSU MANAGER",
    page_icon="💰",
    layout="wide"
)

DATA.mkdir(exist_ok=True)

TASK_COLUMNS = [
    "title", "site", "points", "minutes",
    "minimum_age", "status", "url", "notes"
]

TRANSACTION_COLUMNS = [
    "date", "site", "points", "status", "minutes", "memo"
]

def load_csv(path, columns):
    if path.exists():
        return pd.read_csv(path, encoding="utf-8-sig").reindex(
            columns=columns
        ).fillna("")
    return pd.DataFrame(columns=columns)

def save_csv(df, path):
    df.to_csv(path, index=False, encoding="utf-8-sig")

tasks = load_csv(TASKS, TASK_COLUMNS)
transactions = load_csv(TRANSACTIONS, TRANSACTION_COLUMNS)

st.title("💰 POIKATSU MANAGER")
st.caption("YOUR PERSONAL POINT DASHBOARD")

confirmed = pd.to_numeric(
    transactions.loc[
        transactions["status"] == "確定", "points"
    ], errors="coerce"
).fillna(0).sum()

pending = pd.to_numeric(
    transactions.loc[
        transactions["status"] == "判定中", "points"
    ], errors="coerce"
).fillna(0).sum()

c1, c2, c3 = st.columns(3)
c1.metric("確定ポイント", f"{confirmed:,.0f} pt")
c2.metric("判定中ポイント", f"{pending:,.0f} pt")
c3.metric("登録案件数", f"{len(tasks)} 件")

st.divider()

menu = st.sidebar.radio(
    "メニュー",
    ["ダッシュボード", "案件一覧", "案件登録",
     "ポイント記録", "レポート"]
)

if menu == "ダッシュボード":
    st.header("ダッシュボード")
    st.subheader("登録案件")
    if tasks.empty:
        st.info("まだ案件が登録されていません。")
    else:
        st.dataframe(tasks, use_container_width=True)

elif menu == "案件一覧":
    st.header("案件一覧")

    if tasks.empty:
        st.info("案件がありません。")
    else:
        for i, row in tasks.iterrows():
            with st.expander(str(row["title"])):
                st.write(f"サイト：{row['site']}")
                st.write(f"ポイント：{row['points']} pt")
                st.write(f"目安時間：{row['minutes']} 分")
                st.write(f"状態：{row['status']}")
                if str(row["url"]).startswith("https://"):
                    st.link_button("案件ページを開く", row["url"])

                with st.form(f"edit_{i}"):
                    title = st.text_input("案件名", str(row["title"]))
                    site = st.text_input("サイト", str(row["site"]))
                    points = st.number_input(
                        "ポイント", min_value=0,
                        value=int(float(row["points"] or 0))
                    )
                    minutes = st.number_input(
                        "目安時間（分）", min_value=0,
                        value=int(float(row["minutes"] or 0))
                    )
                    age = st.number_input(
                        "最低年齢", min_value=0, max_value=120,
                        value=int(float(row["minimum_age"] or 0))
                    )
                    status = st.selectbox(
                        "状態",
                        ["未確認", "進行中", "完了", "対象外"],
                        index=["未確認", "進行中", "完了", "対象外"].index(
                            str(row["status"])
                            if str(row["status"]) in
                            ["未確認", "進行中", "完了", "対象外"]
                            else "未確認"
                        )
                    )
                    url = st.text_input("URL", str(row["url"]))
                    notes = st.text_area("メモ", str(row["notes"]))

                    if st.form_submit_button("変更を保存"):
                        tasks.loc[i] = [
                            title, site, points, minutes,
                            age, status, url, notes
                        ]
                        save_csv(tasks, TASKS)
                        st.success("変更を保存しました。")
                        st.rerun()

                if st.button("この案件を削除", key=f"delete_{i}"):
                    tasks = tasks.drop(index=i).reset_index(drop=True)
                    save_csv(tasks, TASKS)
                    st.success("案件を削除しました。")
                    st.rerun()

elif menu == "案件登録":
    st.header("新しい案件を登録")

    with st.form("new_task"):
        title = st.text_input("案件名")
        site = st.text_input("ポイントサイト")
        points = st.number_input("獲得ポイント", min_value=0)
        minutes = st.number_input("目安時間（分）", min_value=0)
        age = st.number_input(
            "最低年齢", min_value=0, max_value=120, value=18
        )
        status = st.selectbox(
            "状態", ["未確認", "進行中", "完了", "対象外"]
        )
        url = st.text_input("案件URL")
        notes = st.text_area("注意事項")

        submitted = st.form_submit_button("案件を登録")

        if submitted:
            if not title.strip():
                st.error("案件名を入力してください。")
            else:
                new_row = pd.DataFrame([{
                    "title": title,
                    "site": site,
                    "points": points,
                    "minutes": minutes,
                    "minimum_age": age,
                    "status": status,
                    "url": url,
                    "notes": notes
                }])
                tasks = pd.concat(
                    [tasks, new_row], ignore_index=True
                )
                save_csv(tasks, TASKS)
                st.success("案件を登録しました！")
                st.rerun()

elif menu == "ポイント記録":
    st.header("ポイント獲得記録")

    with st.form("new_transaction"):
        date = st.date_input("記録日", datetime.now().date())
        site = st.text_input("ポイントサイト")
        points = st.number_input("ポイント", min_value=0)
        status = st.selectbox("判定状態", ["判定中", "確定"])
        minutes = st.number_input("作業時間（分）", min_value=0)
        memo = st.text_input("メモ")

        if st.form_submit_button("記録を保存"):
            new_row = pd.DataFrame([{
                "date": str(date),
                "site": site,
                "points": points,
                "status": status,
                "minutes": minutes,
                "memo": memo
            }])
            transactions = pd.concat(
                [transactions, new_row], ignore_index=True
            )
            save_csv(transactions, TRANSACTIONS)
            st.success("ポイントを記録しました！")
            st.rerun()

    st.subheader("記録一覧")
    st.dataframe(transactions, use_container_width=True)

elif menu == "レポート":
    st.header("ポイ活レポート")
    report_path = BASE / "reports" / "report.md"

    if report_path.exists():
        st.markdown(report_path.read_text(encoding="utf-8"))
    else:
        st.info("まだレポートがありません。")
