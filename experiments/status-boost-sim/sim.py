"""Does a temporary status boost leave a lasting citation advantage?

A toy model of the question Azoulay, Stuart & Wang (2014) asked with real data. Papers of varying
quality collect citations year by year. Halfway through, the authors of half the papers win a prize,
which doubles how often their papers get cited for two years. After that the prize does nothing
directly. We compare papers of matched quality with and without the prize, under two citing rules:

  alpha = 0    people cite in proportion to quality alone
  alpha = 0.8  people also cite what is already well cited (preferential attachment)
  alpha = 1    linear preferential attachment, kept in results.json for comparison

Run:  python experiments/status-boost-sim/sim.py
Writes results.json next to this file and attachments/status-boost-sim.png in the vault.
"""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
VAULT = HERE.parents[1]

PARAMS = {
    "n_papers": 2000,
    "years": 25,
    "citations_per_paper_per_year": 3,
    "quality_lognormal_sigma": 0.5,
    "prize_year": 5,
    "boost_years": 2,
    "boost_multiplier": 2.0,
    "alphas": [0.0, 0.8, 1.0],
    "plotted_alphas": [0.0, 0.8],
    "seeds": 60,
}


def run(alpha: float, seed: int, p=PARAMS) -> np.ndarray:
    """Returns annual citations, shape (years, papers). Even-indexed papers (after sorting by
    quality) get the prize, so treated and control papers are matched on quality."""
    rng = np.random.default_rng(seed)
    n = p["n_papers"]
    quality = np.sort(rng.lognormal(0.0, p["quality_lognormal_sigma"], n))
    treated = np.arange(n) % 2 == 0
    cites = np.zeros(n)
    annual = np.zeros((p["years"], n))
    for year in range(p["years"]):
        weight = quality * (cites + 1.0) ** alpha
        if p["prize_year"] <= year < p["prize_year"] + p["boost_years"]:
            weight = np.where(treated, weight * p["boost_multiplier"], weight)
        new = rng.multinomial(n * p["citations_per_paper_per_year"], weight / weight.sum())
        annual[year] = new
        cites += new
    return annual


def summarize(alpha: float) -> dict:
    """Ratios are prize ÷ no-prize. 'pooled' sums citations over all runs before dividing (so a
    few runaway papers in one run don't dominate); lo95/hi95 are the middle 95% of single runs."""
    n = PARAMS["n_papers"]
    treated = np.arange(n) % 2 == 0
    runs = np.array([run(alpha, seed) for seed in range(PARAMS["seeds"])])  # runs, years, papers
    t_annual, c_annual = runs[:, :, treated].sum(2), runs[:, :, ~treated].sum(2)
    t_cum, c_cum = t_annual.cumsum(1), c_annual.cumsum(1)
    totals = runs.sum(1)  # runs, papers
    top = max(1, n // 100)
    top1_share = float(np.mean([np.sort(tt)[-top:].sum() / tt.sum() for tt in totals]))

    def band(t, c):
        per_run = t / c
        return {
            "pooled": np.round(t.sum(0) / c.sum(0), 3).tolist(),
            "lo95": np.round(np.percentile(per_run, 2.5, axis=0), 3).tolist(),
            "hi95": np.round(np.percentile(per_run, 97.5, axis=0), 3).tolist(),
        }

    p0, k, last = PARAMS["prize_year"], PARAMS["boost_years"], PARAMS["years"] - 1

    def at(t, c, year):
        per_run = t[:, year] / c[:, year]
        return {"pooled": round(float(t[:, year].sum() / c[:, year].sum()), 3),
                "lo95": round(float(np.percentile(per_run, 2.5)), 3),
                "hi95": round(float(np.percentile(per_run, 97.5)), 3)}

    return {
        "alpha": alpha,
        "top1pct_share_of_citations": round(top1_share, 3),
        "annual_ratio_by_year": band(t_annual, c_annual),
        "cumulative_ratio_by_year": band(t_cum, c_cum),
        "summary": {
            "annual_ratio_last_boost_year": at(t_annual, c_annual, p0 + k - 1),
            "annual_ratio_1y_after_boost": at(t_annual, c_annual, p0 + k),
            "annual_ratio_5y_after_boost": at(t_annual, c_annual, p0 + k + 4),
            "annual_ratio_final_year": at(t_annual, c_annual, last),
            "cumulative_ratio_final_year": at(t_cum, c_cum, last),
        },
    }


def plot(results: list, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, ink2, grid = "#1f1f1f", "#6b6b6b", "#e6e6e6"
    colors = {0.0: "#257de0", 0.8: "#f47230"}  # validated categorical slots 1 and 2
    names = {0.0: "Cite by quality only (alpha = 0)", 0.8: "Also cite what is already cited (alpha = 0.8)"}
    short = {0.0: "quality only", 0.8: "preferential\nattachment"}
    years = np.arange(PARAMS["years"])
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    p0, k = PARAMS["prize_year"], PARAMS["boost_years"]
    ax.axvspan(p0 - 0.5, p0 + k - 0.5, color="#f0f0f0", lw=0, zorder=0)
    ax.text(p0 + k / 2 - 0.5, 2.46, "prize\nboost", ha="center", va="top", color=ink2, fontsize=8)
    ax.axhline(1.0, color=ink2, lw=1, zorder=1)
    for r in [r for r in results if r["alpha"] in PARAMS["plotted_alphas"]]:
        a = r["alpha"]
        band = r["annual_ratio_by_year"]
        ax.fill_between(years, band["lo95"], band["hi95"], color=colors[a], alpha=0.15, lw=0, zorder=2)
        ax.plot(years, band["pooled"], color=colors[a], lw=2, ls="-" if a > 0 else (0, (4, 2)),
                label=names[a], zorder=3, solid_capstyle="round")
        ax.text(years[-1] + 0.4, band["pooled"][-1] + (0.04 if a > 0 else -0.04), short[a], color=ink,
                fontsize=9, va="bottom" if a > 0 else "top")
    ax.set_xlim(-0.5, years[-1] + 6)
    ax.set_xticks(range(0, years[-1] + 1, 5))
    ax.set_ylim(0.8, 2.5)
    ax.set_xlabel("Year", color=ink2, fontsize=9)
    ax.set_ylabel("Citations per year, prize ÷ no prize", color=ink2, fontsize=9)
    ax.set_title("A two-year boost fades at once when citing tracks quality, and lingers when it tracks citations",
                 color=ink, fontsize=10, loc="left")
    ax.grid(axis="y", color=grid, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(grid)
    ax.tick_params(colors=ink2, labelsize=8)
    ax.legend(frameon=False, fontsize=8, loc="center right", bbox_to_anchor=(1, 0.62), labelcolor=ink)
    fig.text(0.01, 0.01, f"Line: citations pooled over {PARAMS['seeds']} runs of {PARAMS['n_papers']} quality-matched papers; "
             "shading: middle 95% of single runs. experiments/status-boost-sim/sim.py",
             color=ink2, fontsize=7)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path)


def main():
    results = [summarize(a) for a in PARAMS["alphas"]]
    out = {"params": PARAMS, "results": results}
    (HERE / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    fig = VAULT / "attachments" / "status-boost-sim.png"
    fig.parent.mkdir(exist_ok=True)
    plot(results, fig)
    for r in results:
        print(f"alpha={r['alpha']} top1%={r['top1pct_share_of_citations']}: " + json.dumps(r["summary"]))
    print(f"wrote {HERE / 'results.json'} and {fig}")


if __name__ == "__main__":
    main()
