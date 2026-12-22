from __future__ import annotations
import csv
from pathlib import Path
from datetime import datetime, timezone, timedelta

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
JST = timezone(timedelta(hours=9))

def read_csv(path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def number(value):
    try:
        return float(str(value).replace(",", "").strip() or 0)
    except (TypeError, ValueError):
        return 0.0

def yen_points(value):
    n = number(value)
    return f"{n:,.0f}"

def main():
    tasks = read_csv(DATA / "tasks.csv")
    records = read_csv(DATA / "transactions.csv")

    # Rank tasks by estimated points per minute.
    ranked = []
    for row in tasks:
        title = row.get("title", "").strip()
        if not title:
            continue
        points = number(row.get("points"))
        minutes = number(row.get("minutes"))
        age_min = number(row.get("minimum_age"))
        status = (row.get("status") or "未確認").strip()
        if status in ("完了", "対象外"):
            continue
        rate = points / minutes if minutes > 0 else 0
        ranked.append((rate, points, minutes, title, row, age_min))
    ranked.sort(reverse=True, key=lambda x: x[0])

    confirmed = sum(number(r.get("points")) for r in records if r.get("status") == "確定")
    pending = sum(number(r.get("points")) for r in records if r.get("status") == "判定中")
    total_minutes = sum(number(r.get("minutes")) for r in records)
    hourly = (confirmed / total_minutes * 60) if total_minutes > 0 else 0

    now = datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")
    lines = [
        "# ポイ活レポート",
        "",
        f"- 更新日時: {now}",
        "- このレポートは登録済みデータを集計したものです。案件の新着やポイント付与をサイトから自動取得したものではありません。",
        "",
        "## 今月の集計（transactions.csvに入力した記録）",
        f"- 確定ポイント: **{yen_points(confirmed)} pt**",
        f"- 判定中ポイント: **{yen_points(pending)} pt**",
        f"- 記録した作業時間: **{total_minutes:.0f} 分**",
        f"- 確定ポイントの時給換算: **{hourly:.1f} pt/時間**",
        "",
        "## おすすめ候補（登録した案件のうち、未完了・対象外以外）",
    ]
    if ranked:
        lines += ["", "| 案件 | 目安pt | 目安時間 | pt/分 | 最低年齢 | 状態 |", "|---|---:|---:|---:|---:|---|"]
        for rate, points, minutes, title, row, age_min in ranked[:20]:
            lines.append(
                f"| {title.replace('|', '/')} | {points:.0f} | {minutes:.0f}分 | {rate:.2f} | "
                f"{age_min:.0f}歳 | {(row.get('status') or '未確認').replace('|', '/')} |"
            )
    else:
        lines += ["", "案件がまだ登録されていません。data/tasks.csv に自分で確認した案件を追加してください。"]

    lines += [
        "",
        "## 安全チェック",
        "- 年齢・居住地・初回利用・達成条件・期限を公式ページで確認してください。",
        "- 有料登録、購入、口座開設などは、費用・解約条件を理解してから本人が判断してください。",
        "- アンケートは本人の実際の状況・意見で回答してください。AIに事実や体験を作らせないでください。",
        "- 自動ログイン、連続クリック、自動回答、CAPTCHA回避、規約で禁止されたスクレイピングは行わないでください。",
        "",
    ]
    
    report = "\n".join(lines)

    # reportsフォルダを作成
    REPORT_DIR = BASE / "reports"
    REPORT_DIR.mkdir(exist_ok=True)

    # レポートを保存
    report_path = REPORT_DIR / "report.md"
    report_path.write_text(report, encoding="utf-8")

    print(f"レポートを保存しました: {report_path}")
    print(report)


if __name__ == "__main__":
    main()
