"""Checks that the new model agrees with the baseline and behaves sensibly."""

import importlib.util
from pathlib import Path

import numpy as np

from spar_sim.model import detection_shape, simulate
from spar_sim.params import load_instruments, load_policy

ROOT = Path(__file__).resolve().parent.parent
POLICY = load_policy()


def _baseline():
    spec = importlib.util.spec_from_file_location("baseline", ROOT / "baseline" / "compliance_model.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _draws(d, n=200, sd=np.nan, f=np.nan, coll=0.0):
    return {"detection_max": np.full(n, d), "noise_sd": np.full(n, sd), "false_alarm": np.full(n, f),
            "collusion_share": np.full(n, coll), "collusion_multiplier": np.full(n, 0.25)}


def test_threshold_matches_baseline():
    # Baseline: minimum audit rate = p / (d * a) = 10 / (0.8 * 50) = 0.25
    base = _baseline()
    assert np.isclose(base.minimum_audit_probability(10, 0.8, 50), 0.25)
    out = simulate(_draws(0.8), "compute", 50, 0.25, POLICY, np.inf, np.random.default_rng(0))
    assert np.allclose(out["rho_needed_no_cap"], 0.25)


def test_binary_instrument_switches_at_threshold():
    rng = np.random.default_rng(1)
    below = simulate(_draws(0.8), "compute", 50, 0.20, POLICY, np.inf, rng)
    above = simulate(_draws(0.8), "compute", 50, 0.30, POLICY, np.inf, rng)
    assert np.allclose(below["evaded_share"], POLICY["max_underreport_share"])
    assert np.allclose(above["evaded_share"], 0.0)


def test_noisy_instrument_leaves_shaving_inside_noise_band():
    # Even with certain audits, small under-reports below the alarm threshold pay.
    out = simulate(_draws(0.9, sd=0.03, f=0.02), "compute", 50, 1.0, POLICY, np.inf, np.random.default_rng(2))
    shave = out["median_firm_underreport"]
    assert np.all(shave > 0) and np.all(shave < 0.15)


def test_detection_shape_false_alarm_at_zero():
    shape = detection_shape(np.array([0.0]), np.array([0.05]), np.array([0.02]))
    assert np.isclose(shape[0, 0], 0.02)


def test_flat_cap_hurts_large_developers_only():
    rng = np.random.default_rng(3)
    cap = POLICY["penalty_cap_flat"]
    few = simulate(_draws(0.8), "compute", 4, 0.5, POLICY, cap, rng)
    many = simulate(_draws(0.8), "compute", 200, 0.5, POLICY, cap, rng)
    assert few["evaded_share"].mean() > 0.3
    assert many["evaded_share"].mean() < 0.05


def test_ranges_load():
    ids = [i.instrument_id for i in load_instruments()]
    assert ids == ["CI-02a", "CI-03+04", "CI-05", "CI-02b"]


# ---- Added 20 Oct: per-instrument checking rates, punishment, scenarios, input checks ----

from spar_sim.checks import check_all, check_rows  # noqa: E402
from spar_sim.model import fine_multiple_needed  # noqa: E402
from spar_sim.params import read_rows  # noqa: E402


def test_fine_needed_matches_simulated_switch():
    # Binary instrument checked yearly with d = 0.5: needs a fine of 2x the gain.
    p = POLICY["permit_price"]
    assert np.isclose(fine_multiple_needed(1.0, 0.5), 2.0)
    for mult, expect_hidden in ((1.9, True), (2.1, False)):
        draws = dict(_draws(0.5), penalty_slope=np.full(200, mult * p))
        out = simulate(draws, "compute", 50, 1.0, POLICY, np.inf, np.random.default_rng(4))
        assert np.allclose(out["evaded_share"], POLICY["max_underreport_share"] if expect_hidden else 0.0)


def test_sanction_probability_scales_threshold():
    # Halving the chance of punishment doubles the audit rate needed.
    d = dict(_draws(0.8), sanction_probability=np.full(200, 0.5))
    out = simulate(d, "compute", 50, 0.5, POLICY, np.inf, np.random.default_rng(5))
    assert np.allclose(out["rho_needed_no_cap"], 0.5)


def test_per_world_audit_rate():
    rho = np.where(np.arange(200) < 100, 0.2, 0.3)  # below and above the 0.25 threshold
    out = simulate(_draws(0.8), "compute", 50, rho, POLICY, np.inf, np.random.default_rng(6))
    assert np.allclose(out["evaded_share"][:100], POLICY["max_underreport_share"])
    assert np.allclose(out["evaded_share"][100:], 0.0)


def test_every_instrument_has_a_checking_rate():
    for inst in load_instruments():
        assert "natural_audit_rate" in inst.ranges, inst.instrument_id


def test_new_draws_do_not_change_old_ones():
    # natural_audit_rate is drawn last, so earlier inputs match runs 1 and 2 for the same seed.
    inst = load_instruments()[1]
    a = inst.draw(np.random.default_rng(7), 50)
    del inst.ranges["natural_audit_rate"]
    b = inst.draw(np.random.default_rng(7), 50)
    for k in ("detection_max", "noise_sd", "false_alarm"):
        assert np.array_equal(a[k], b[k])


def test_scenario_overrides_only_listed_rows():
    main = {i.instrument_id: i for i in load_instruments()}
    worst = {i.instrument_id: i for i in load_instruments(scenario="worst_case")}
    assert worst["CI-05"].ranges["concealment_multiplier"].central < main["CI-05"].ranges["concealment_multiplier"].central
    assert worst["CI-05"].ranges["detection_unconcealed"] == main["CI-05"].ranges["detection_unconcealed"]


def test_input_files_pass_checks():
    assert check_all() == []


def test_checks_catch_bad_rows():
    rows = read_rows(ROOT / "data" / "placeholder_ranges.csv")
    bad = [dict(rows[1], low="0.9", central="0.5", high="0.6"),           # out of order
           dict(rows[2], parameter="x", status="made up"),               # unknown status
           dict(rows[1], parameter="detection_y", source="", status="evidence"),  # no source
           dict(rows[1], parameter="detection_z", high="1.4")]           # above 1
    errors = check_rows(bad, "test")
    assert len(errors) == 4


# ---- Added 20 Oct: combined regime ----

from spar_sim import regime as R  # noqa: E402
from spar_sim.params import load_regime  # noqa: E402


def _regime_inputs(n=3000, scenario=None, seed=8, lenient=False):
    ins = {i.instrument_id: i for i in load_instruments(scenario=scenario)}
    return R.draw_inputs(ins, load_regime(scenario), np.random.default_rng(seed), n, lenient)


def test_route_choice_never_needs_less_than_multiplied():
    for scen in (None, "worst_case"):
        x = _regime_inputs(scenario=scen)
        need, _ = R.fine_needed(x)
        assert np.all(need >= R.fine_needed_multiplied(x) - 1e-12)


def test_single_route_matches_one_instrument_formula():
    # If tampering and hidden sites cost all of the gain, only route 1 is left.
    x = _regime_inputs(n=50)
    x = dict(x, tamper_cost=np.ones(50), hidden_site_cost=np.ones(50))
    need, route = R.fine_needed(x)
    p = 1 - (1 - x["verifier_catch"] * x["verifier_rate"]) * (1 - x["meter_catch_intact"] * x["meter_rate"])
    assert np.allclose(need, 1 / p) and np.all(route == 0)


def test_perfecting_never_hurts_and_removing_never_helps():
    x = _regime_inputs()
    need, _ = R.fine_needed(x)
    for name in R.INSTRUMENTS:
        assert np.all(R.fine_needed(x, perfect=name)[0] <= need + 1e-12)
        assert np.all(R.fine_needed(x, drop=name)[0] >= need - 1e-12)


def test_route_catch_matches_monte_carlo():
    # Draw each check separately and count catches: the closed form should match.
    rng = np.random.default_rng(9)
    x = {k: v[:1] for k, v in _regime_inputs(n=1).items()}
    p = R.route_catch(x)
    n = 200_000
    ver = rng.random(n) < x["verifier_rate"][0]
    ver_hit = rng.random(n)
    met = (rng.random(n) < x["meter_rate"][0]) & (rng.random(n) < x["meter_catch_intact"][0])
    tam = (rng.random(n) < x["meter_rate"][0]) & (rng.random(n) < x["tamper_detection"][0])
    sat = (rng.random(n) < x["satellite_rate"][0]) & (rng.random(n) < x["satellite_catch"][0])
    vc = x["verifier_catch"][0]
    sim = {
        "monitored": np.mean((ver & (ver_hit < vc)) | met),
        "tamper": np.mean((ver & (ver_hit < vc * x["verifier_tamper_factor"][0])) | tam),
        "hidden_site": np.mean((ver & (ver_hit < vc * x["verifier_hidden_factor"][0])) | sat),
    }
    for r in R.ROUTES:
        assert abs(sim[r] - p[r][0]) < 0.005, r


# ---- Added 20 Oct: run size ----

def test_site_detection_is_half_at_p50():
    x = _regime_inputs(n=20)
    d = R.site_detection(x["site_p50_mw"], x)
    assert np.allclose(d, x["satellite_catch"] / 2)


def test_one_huge_site_matches_size_free_route():
    # A very large run in one site is seen at the full catch rate, as in the fourth run.
    x = _regime_inputs(n=200)
    need, sites = R.hidden_route_by_size(x, 1e12, max_sites=1)  # big enough for steepness 1 (seventh run)
    p = R.route_catch(x)["hidden_site"]
    assert np.allclose(need, (1 - x["hidden_site_cost"]) / p, rtol=1e-6) and np.all(sites == 1)


def test_bigger_runs_never_need_a_bigger_fine_for_the_hidden_route():
    x = _regime_inputs(n=300)
    prev = None
    for g in np.geomspace(1e3, 1e6, 15):
        need, _ = R.hidden_route_by_size(x, g)
        if prev is not None:
            assert np.all(need <= prev + 1e-9)
        prev = need


def test_threshold_time_is_sensible():
    # 100k H100s at 40% utilisation reach 1e26 FLOP in about a month.
    assert 25 < R.days_to_threshold(100_000) < 35


# ---- Added 25 Nov: seventh run ----

def test_recheck_uses_no_random_draws_and_only_helps_a_lenient_verifier():
    from spar_sim.params import Range
    inst = {i.instrument_id: i for i in load_instruments()}["CI-02b"]
    with_r = inst.draw(np.random.default_rng(5), 500)
    without = dict(inst.ranges)
    without.pop("recheck_rate")
    inst_no = type(inst)(inst.instrument_id, inst.name, inst.margin, without)
    no_r = inst_no.draw(np.random.default_rng(5), 500)
    # Same draws for everything else, so earlier runs reproduce.
    for k in ("detection_max", "collusion_share", "natural_audit_rate"):
        assert np.array_equal(with_r[k], no_r[k])
    # A recheck can only raise a lenient verifier's catch rate, and never above an honest one.
    assert np.all(with_r["collusion_multiplier"] >= no_r["collusion_multiplier"])
    assert np.all(with_r["collusion_multiplier"] <= 1)
    # A zero recheck rate changes nothing.
    zero = dict(inst.ranges, recheck_rate=Range(0.0, 0.0, 0.0, "scenario", ""))
    z = type(inst)(inst.instrument_id, inst.name, inst.margin, zero).draw(np.random.default_rng(5), 500)
    assert np.allclose(z["collusion_multiplier"], no_r["collusion_multiplier"])


def test_dearer_splitting_never_needs_a_bigger_fine():
    x = _regime_inputs(n=300)
    prev = None
    for c in (0.0, 0.01, 0.03, 0.08, 0.2):
        need, _ = R.hidden_route_by_size(dict(x, split_cost_per_site=np.full(300, c)), 3000)
        if prev is not None:
            assert np.all(need <= prev + 1e-9)
        prev = need


def test_splitting_does_not_help_when_detection_grows_in_proportion_to_power():
    # With steepness 1 and small sites, finding any of k sites is about as likely as finding one big one,
    # so free splitting gains the cheater almost nothing.
    x = _regime_inputs(n=50)
    x = dict(x, site_steepness=np.full(50, 1.0), site_p50_mw=np.full(50, 1e4), split_cost_per_site=np.zeros(50))
    one, _ = R.hidden_route_by_size(x, 3000, max_sites=1)
    many, _ = R.hidden_route_by_size(x, 3000)
    assert np.all(many <= one * 1.01)


# ---- Added 9 Dec: eighth run ----

def test_site_cap_is_read_from_the_inputs_and_respected():
    x = _regime_inputs(n=300)
    assert np.all(x["max_sites"] == 4)
    for g in (1000, 3000, 30000):
        _, sites = R.hidden_route_by_size(dict(x, split_cost_per_site=np.zeros(300)), g)
        assert sites.max() <= 4


def test_site_cap_uses_no_random_draws():
    # Dropping the fixed max_sites row leaves every other draw unchanged, so the cap's effect is traceable.
    ins = {i.instrument_id: i for i in load_instruments()}
    rr = load_regime()
    with_cap = R.draw_inputs(ins, rr, np.random.default_rng(3), 200)
    without = R.draw_inputs(ins, {k: v for k, v in rr.items() if k != "max_sites"}, np.random.default_rng(3), 200)
    for k, v in without.items():
        assert np.array_equal(v, with_cap[k]), k


def test_a_looser_cap_never_needs_a_smaller_fine():
    # Allowing more sites can only give the cheater more options.
    x = _regime_inputs(n=300)
    prev = None
    for cap in (1, 2, 4, 16, 64):
        need, _ = R.hidden_route_by_size(x, 3000, max_sites=cap)
        if prev is not None:
            assert np.all(need >= prev - 1e-9)
        prev = need
