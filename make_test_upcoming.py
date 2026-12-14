from pathlib import Path
import pandas as pd

DATA_PATH = Path("race_data.csv")
UPCOMING_PATH = Path("upcoming_entries.csv")


def main():
    if not DATA_PATH.exists():
        print("race_data.csv が見つかりません。")
        return

    df = pd.read_csv(DATA_PATH, dtype=str).fillna("")
    if df.empty:
        print("race_data.csv が空です。")
        return

    # 最新の開催日から代表的なレース（できれば11Rか頭数が多いレース）を1つ選ぶ
    latest_date = sorted([d for d in df["開催日"].unique() if d])[-1]
    sub = df[df["開催日"] == latest_date].copy()
    race_counts = sub.groupby(["race_id", "競馬場", "レース名"]).size().reset_index(name="頭数")
    target = race_counts.sort_values(["頭数", "race_id"], ascending=[False, False]).iloc[0]

    rid = target["race_id"]
    race_rows = df[df["race_id"] == rid].copy()

    # 出馬表に必要な列だけ抜き出して upcoming_entries.csv に保存（結果列は含めない）
    keep_cols = [
        "race_id", "開催日", "競馬場", "レース名", "グレード",
        "芝ダート", "距離", "回り", "枠番", "馬番", "馬名",
        "性齢", "斤量", "騎手名", "調教師", "父", "母父"
    ]
    out_df = race_rows[[c for c in keep_cols if c in race_rows.columns]].copy()
    if "馬番" in out_df.columns:
        out_df["_num"] = pd.to_numeric(out_df["馬番"], errors="coerce")
        out_df = out_df.sort_values("_num").drop(columns=["_num"])

    out_df.to_csv(UPCOMING_PATH, index=False, encoding="utf-8")
    print(f"テスト用出馬表を作成しました！ -> {target['競馬場']} {target['レース名']} ({rid}) / {len(out_df)}頭")
    print("ブラウザをリロードして「もし買っていたら...」を試してみてください。")


if __name__ == "__main__":
    main()