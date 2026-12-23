
import streamlit as st
import pandas as pd
from pathlib import Path
from datetime import datetime
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import create_client

st.set_page_config(
    page_title="POIKATSU MANAGER",
    page_icon="💰",
    layout="wide"
)

# -------------------------
# Secrets
# -------------------------

def required_secret(name):
    try:
        return st.secrets[name]
    except (KeyError, StreamlitSecretNotFoundError):
        st.error(
            f"必須設定 `{name}` が見つかりません。"
            " Streamlit CloudのSecretsに設定してください。"
        )
        st.stop()


# -------------------------
# Supabase接続
# -------------------------

def get_supabase():
    if "supabase_client" not in st.session_state:
        url = required_secret("SUPABASE_URL").strip().rstrip("/")
        key = required_secret("SUPABASE_KEY").strip()

        if not url.startswith("https://"):
            raise ValueError("SUPABASE_URLが不正です")

        if "/rest/v1" in url or "/auth/v1" in url:
            raise ValueError("Supabase URLを確認してください")

        st.session_state["supabase_client"] = create_client(
            url,
            key,
        )

    return st.session_state["supabase_client"]


try:
    supabase = get_supabase()
except Exception as e:
    st.error(f"Supabase接続エラー：{e}")
    st.stop()


def login(supabase):
    try:
        session = supabase.auth.get_session()
    except Exception as e:
        st.error(f"認証状態を確認できませんでした：{e}")
        return False

    if session is not None:
        return True

    st.title("💰 POIKATSU MANAGER")
    st.subheader("メールコードでログイン")

    pending_email = st.session_state.get("pending_auth_email")
    if not pending_email:
        with st.form("request_email_code"):
            email = st.text_input("メールアドレス")
            send_code = st.form_submit_button(
                "認証コードを送信",
                use_container_width=True,
            )

        if send_code:
            email = email.strip()
            if not email:
                st.error("メールアドレスを入力してください。")
            else:
                try:
                    supabase.auth.sign_in_with_otp({
                        "email": email,
                        "options": {"should_create_user": False},
                    })
                    st.session_state["pending_auth_email"] = email
                    pending_email = email
                    st.success("認証コードを送信しました。メールを確認してください。")
                except Exception as e:
                    st.error(f"認証コードの送信に失敗しました：{e}")

    if pending_email:
        st.caption(f"送信先: {pending_email}")

        with st.form("verify_email_code"):
            token = st.text_input("メールに届いた6桁の認証コード", max_chars=6)
            verify_code = st.form_submit_button(
                "ログイン",
                use_container_width=True,
            )

        if verify_code:
            if not token.strip():
                st.error("認証コードを入力してください。")
            else:
                try:
                    response = supabase.auth.verify_otp({
                        "email": pending_email,
                        "token": token.strip(),
                        "type": "email",
                    })
                    if response.session is None:
                        st.error("認証セッションを取得できませんでした。コードを再送してください。")
                    else:
                        st.session_state.pop("pending_auth_email", None)
                        st.rerun()
                except Exception as e:
                    st.error(f"認証コードを確認できませんでした：{e}")

        if st.button("認証コードを再送信"):
            try:
                supabase.auth.sign_in_with_otp({
                    "email": pending_email,
                    "options": {"should_create_user": False},
                })
                st.success("認証コードを再送信しました。")
            except Exception as e:
                st.error(f"認証コードの再送信に失敗しました：{e}")

        if st.button("別のメールアドレスを使う"):
            st.session_state.pop("pending_auth_email", None)
            st.rerun()

    return False


if not login(supabase):
    st.stop()


# -------------------------
# データ取得
# -------------------------

TASK_COLUMNS = [
    "id", "title", "site", "points", "minutes",
    "minimum_age", "status", "url", "notes"
]

TRANSACTION_COLUMNS = [
    "id", "date", "site", "points",
    "status", "minutes", "memo"
]


# -------------------------
# データ取得
# -------------------------

TASK_COLUMNS = [
    "id", "title", "site", "points", "minutes",
    "minimum_age", "status", "url", "notes"
]

TRANSACTION_COLUMNS = [
    "id", "date", "site", "points",
    "status", "minutes", "memo"
]


def load_data(table, columns):
    try:
        response = (
            supabase.table(table)
            .select("*")
            .order("created_at", desc=True)
            .execute()
        )

        return pd.DataFrame(
            response.data,
            columns=columns
        )

    except Exception as e:
        st.error(f"{table}の読み込みに失敗しました：{e}")
        st.stop()
# -------------------------
# データ読み込み
# -------------------------

tasks = load_data("tasks", TASK_COLUMNS)

transactions = load_data(
    "transactions",
    TRANSACTION_COLUMNS
)

def save_error(e):
    st.error(f"保存に失敗しました：{e}")


# -------------------------
# ヘッダー
# -------------------------

st.title("💰 POIKATSU MANAGER")
st.caption("YOUR PERSONAL POINT DASHBOARD")

if st.sidebar.button("ログアウト"):
    try:
        supabase.auth.sign_out()
        st.session_state.pop("pending_auth_email", None)
        st.rerun()
    except Exception as e:
        st.error(f"ログアウトに失敗しました：{e}")

# -------------------------
# ポイント集計
# -------------------------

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
    [
        "ダッシュボード",
        "案件一覧",
        "案件登録",
        "ポイント記録",
        "レポート"
    ]
)

# -------------------------
# ダッシュボード
# -------------------------

if menu == "ダッシュボード":

    st.header("ダッシュボード")
    st.subheader("登録案件")

    if tasks.empty:
        st.info("まだ案件が登録されていません。")
    else:
        st.dataframe(
            tasks.drop(columns=["id"], errors="ignore"),
            use_container_width=True
        )

    st.subheader("最近のポイント記録")

    if transactions.empty:
        st.info("記録がありません。")
    else:
        st.dataframe(
            transactions.drop(columns=["id"], errors="ignore"),
            use_container_width=True
        )

# -------------------------
# 案件一覧
# -------------------------

elif menu == "案件一覧":

    st.header("案件一覧")

    if tasks.empty:
        st.info("案件がありません。")

    else:
        for _, row in tasks.iterrows():

            task_id = int(row["id"])

            with st.expander(str(row["title"])):

                st.write(f"サイト：{row['site']}")
                st.write(f"ポイント：{row['points']} pt")
                st.write(f"目安時間：{row['minutes']} 分")
                st.write(f"状態：{row['status']}")

                if str(row["url"]).startswith("https://"):
                    st.link_button(
                        "案件ページを開く",
                        row["url"]
                    )

                with st.form(f"edit_{task_id}"):

                    title = st.text_input(
                        "案件名", str(row["title"])
                    )

                    site = st.text_input(
                        "サイト", str(row["site"])
                    )

                    points = st.number_input(
                        "ポイント",
                        min_value=0,
                        value=int(row["points"] or 0)
                    )

                    minutes = st.number_input(
                        "目安時間（分）",
                        min_value=0,
                        value=int(row["minutes"] or 0)
                    )

                    age = st.number_input(
                        "最低年齢",
                        min_value=0,
                        max_value=120,
                        value=int(row["minimum_age"] or 0)
                    )

                    statuses = [
                        "未確認", "進行中", "完了", "対象外"
                    ]

                    status = st.selectbox(
                        "状態",
                        statuses,
                        index=(
                            statuses.index(row["status"])
                            if row["status"] in statuses
                            else 0
                        )
                    )

                    url = st.text_input(
                        "URL", str(row["url"])
                    )

                    notes = st.text_area(
                        "メモ", str(row["notes"])
                    )

                    if st.form_submit_button("変更を保存"):

                        if not title.strip():
                            st.error("案件名を入力してください。")
                        else:
                            try:
                                supabase.table("tasks").update({
                                    "title": title,
                                    "site": site,
                                    "points": points,
                                    "minutes": minutes,
                                    "minimum_age": age,
                                    "status": status,
                                    "url": url,
                                    "notes": notes
                                }).eq("id", task_id).execute()

                                st.success("変更を保存しました！")
                                st.rerun()

                            except Exception as e:
                                save_error(e)

                if st.button(
                    "この案件を削除",
                    key=f"delete_{task_id}"
                ):
                    try:
                        supabase.table("tasks").delete().eq(
                            "id", task_id
                        ).execute()

                        st.success("案件を削除しました。")
                        st.rerun()

                    except Exception as e:
                        save_error(e)

# -------------------------
# 案件登録
# -------------------------

elif menu == "案件登録":

    st.header("新しい案件を登録")

    with st.form("new_task"):

        title = st.text_input("案件名")
        site = st.text_input("ポイントサイト")

        points = st.number_input(
            "獲得ポイント", min_value=0
        )

        minutes = st.number_input(
            "目安時間（分）", min_value=0
        )

        age = st.number_input(
            "最低年齢",
            min_value=0,
            max_value=120,
            value=18
        )

        status = st.selectbox(
            "状態",
            ["未確認", "進行中", "完了", "対象外"]
        )

        url = st.text_input("案件URL")
        notes = st.text_area("注意事項")

        submitted = st.form_submit_button("案件を登録")

        if submitted:

            if not title.strip():
                st.error("案件名を入力してください。")

            else:
                try:
                    supabase.table("tasks").insert({
                        "title": title,
                        "site": site,
                        "points": points,
                        "minutes": minutes,
                        "minimum_age": age,
                        "status": status,
                        "url": url,
                        "notes": notes
                    }).execute()

                    st.success("案件を登録しました！")
                    st.rerun()

                except Exception as e:
                    save_error(e)

# -------------------------
# ポイント記録
# -------------------------

elif menu == "ポイント記録":

    st.header("ポイント獲得記録")

    with st.form("new_transaction"):

        date = st.date_input(
            "記録日",
            datetime.now().date()
        )

        site = st.text_input("ポイントサイト")

        points = st.number_input(
            "ポイント", min_value=0
        )

        status = st.selectbox(
            "判定状態",
            ["判定中", "確定"]
        )

        minutes = st.number_input(
            "作業時間（分）",
            min_value=0
        )

        memo = st.text_input("メモ")

        if st.form_submit_button("記録を保存"):

            try:
                supabase.table("transactions").insert({
                    "date": str(date),
                    "site": site,
                    "points": points,
                    "status": status,
                    "minutes": minutes,
                    "memo": memo
                }).execute()

                st.success("ポイントを記録しました！")
                st.rerun()

            except Exception as e:
                save_error(e)

    st.subheader("記録一覧")

    if transactions.empty:
        st.info("まだ記録がありません。")
    else:
        st.dataframe(
            transactions.drop(columns=["id"], errors="ignore"),
            use_container_width=True
        )

# -------------------------
# レポート
# -------------------------

elif menu == "レポート":

    st.header("ポイ活レポート")

    report_path = (
        Path(__file__).resolve().parent
        / "reports"
        / "report.md"
    )

    if report_path.exists():
        st.markdown(
            report_path.read_text(encoding="utf-8")
        )
    else:
        st.info("まだレポートがありません。")
