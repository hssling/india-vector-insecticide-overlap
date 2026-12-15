from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = (ROOT / "docs" / "ANALYSIS_PLAN.md").read_text(encoding="utf-8")
SEEN = PLAN.split("## What had been seen before registration")[1].split("\n## ")[0]


def test_plan_names_every_display_item():
    for item in ("Table 1", "Fig. 1", "Fig. 2", "Table 2", "Fig. 3", "Table 3", "Supplement"):
        assert item in PLAN, item


def test_plan_states_the_fixed_rules():
    for rule in ("98%", "90%", "RR50", "under 5", "over 10", "20%", "Abbott", "One test is one record", "10 years",
                 "claude-sonnet-5-5", "IRAC", "v11.5", "v1.0.2", "not reported", "reported in both years",
                 "provisional", "PRISMA 2020", "20261215", "1,500", "sand flies", "household", "CIB&RC approval",
                 "operational area", "no causal", "Mazzarri", "8551300", "diagnostic", "intensity", "no_control",
                 "dose_unverified", "history", "life stage", "association tested", "PDF page", "rodenticide",
                 "synergist", "2021 onwards", "Journal of Vector Borne Diseases", "Malaria Threats Map",
                 "never summed", "product-crop pairs", "## Changed before registration"):
        assert rule in PLAN, rule


def test_plan_discloses_what_had_been_seen():
    for value in ("26", "12", "38", "18", "55", "33", "4", "631", "Bti", "row names", "guidance",
                  "22", "102", "titles", "about 22 public-health actives (13", "37", "(19", "1,403", "1,274"):
        assert value in SEEN, value


def test_deviation_log_rows_are_complete_and_numbered():
    log = (ROOT / "docs" / "DEVIATIONS.md").read_text(encoding="utf-8")
    assert "| id | date | change |" in log
    rows = [r for r in log.splitlines() if r.startswith("| DEV-")]
    assert [r.split("|")[1].strip() for r in rows] == [f"DEV-{i}" for i in range(1, len(rows) + 1)]
    assert all(len(r.split("|")) == 7 and r.split("|")[4].strip()[:3] in ("yes", "no ") for r in rows)
