"""Build docs/previous.html from page/template.html and the cached results in cache/."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    peak = json.loads((ROOT / "cache/peak_summary.json").read_text())
    rel = json.loads((ROOT / "cache/reliability_summary.json").read_text())
    r = pd.read_csv(ROOT / "cache/reliability.csv")
    causes = pd.crosstab(r.app, r.failure_reason).to_dict(orient="index")
    k = pd.read_csv(ROOT / "cache/risk.csv")
    risk = (k.groupby("risk_profile")
             .agg(users=("user_id", "nunique"), tx=("status", "size"),
                  fails=("status", lambda s: int((s != "SUCCESS").sum())))
             .reset_index().to_dict(orient="records"))
    data = {"peak": peak, "rel": rel, "causes": causes, "risk": risk,
            "n_rel": int(len(r)), "n_peak": int(sum(v["total"] for v in peak["hourly"].values())),
            "n_risk": int(len(k))}
    html = (ROOT / "page/template.html").read_text().replace(
        "__DATA__", json.dumps(data, separators=(",", ":")))
    (ROOT / "docs/previous.html").write_text(html)
    print("wrote docs/previous.html", len(html))


if __name__ == "__main__":
    main()
