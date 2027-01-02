"""Frozen WaitLab APEX3 continuation paths and adverse controls."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

from waitlab.benchmark import BenchmarkModel, BenchmarkParameters
from waitlab.continuation import first_turn_event, follow_branch
from waitlab.spectral import map_fold_diagnostics

SCALAR_BASE = BenchmarkModel(BenchmarkParameters(
    alpha=3/16, rho=1/4, eta=9/8, L=1/4, pi=1, cbar=3/4, tau=0
))


def scalar(w, k):
    return np.atleast_1d(SCALAR_BASE.with_policy(eta=k).adjustment(w[0]))


def vector(w, k):
    x, y = w
    return np.array([[2., 1.], [1., 1.]]) @ np.array([(x-.5)**2-k, y-.25-.4*x])


S = (scalar, [1/8, 9/8], [1/16, 3/4], [3/4, 7/4], 1/2)
V = (vector, [1/4, 7/20, 1/16], [1/8, 1/8, -1/8], [7/8, 7/8, 1/4], 3/4)


def path_receipt(name, cfg, h):
    f, seed, lo, hi, target = cfg
    out = follow_branch(f, seed, lo, hi, h, target)
    accepted = out["accepted"]
    z = np.array([a["z"] for a in accepted])
    t = np.array([a["t"] for a in accepted])
    fold = np.array([.25, 1.]) if name == "S" else np.array([.5, .45, 0.])
    curve_error, projected_error = None, None
    if len(z):
        if name == "S":
            curve_error = float(np.max(np.abs(z[:, 1]-(.5+z[:, 0]+1/(16*z[:, 0])))))
            projected_error = max(abs(float(SCALAR_BASE.with_policy(eta=k).projected_adjustment(x)))
                                  for x, k in z)
        else:
            curve_error = float(max(np.max(np.abs(z[:, 1]-.25-.4*z[:, 0])),
                                    np.max(np.abs(z[:, 2]-(z[:, 0]-.5)**2))))
    event = first_turn_event(accepted)
    error = None if event is None else float(np.linalg.norm(np.array(event["z"])-fold))
    turn = bool(len(t) and any(t[i, -1] < -1e-3 and np.any(t[i+1:, -1] > 1e-3)
                              for i in range(len(t))))
    # Verify declared numerical and budget receipts independently of tracker gates.
    n = len(seed)-1
    attempts = out["attempts"]
    groups = {}
    chain = bool(attempts and attempts[0]["start_calls"] == 1+2*(n+1)
                 and attempts[0]["start_guard_denials"] == 0)
    attempt_bound = True
    for i, rec in enumerate(attempts):
        groups.setdefault(rec["step_index"], []).append(rec)
        chain = chain and (0 <= rec["start_calls"] <= rec["end_calls"] <= out["calls"]
                           and 0 <= rec["start_guard_denials"] <= rec["end_guard_denials"]
                           <= out["guard_denials"])
        if i:
            prev=attempts[i-1]
            chain = chain and prev["end_calls"] == rec["start_calls"]
            chain = chain and prev["end_guard_denials"] == rec["start_guard_denials"]
        checks=rec["checks"]
        attempt_bound = attempt_bound and (0<=rec["halving"]<=4 and
            rec["h"] == h/(2**rec["halving"]) and len(checks)<=13 and
            [c["updates"] for c in checks] == list(range(len(checks))) and
            rec["end_calls"]-rec["start_calls"] <= 13*(1+2*(n+1))+2*(n+1))
        attempt_bound = attempt_bound and all(c["condition"] is None or
            c["condition"] == "INF" or np.isfinite(c["condition"]) for c in checks)
        if rec["status"] == "ACCEPTED":
            attempt_bound = attempt_bound and all(c["condition"] is None or
                (isinstance(c["condition"],(float,int)) and c["condition"] <= 1e10)
                for c in checks)
    if attempts:
        chain = chain and attempts[-1]["end_calls"] == out["calls"]
        chain = chain and attempts[-1]["end_guard_denials"] == out["guard_denials"]
    groups_ok = bool(groups and sorted(groups)==list(range(len(groups))) and
        all([a["halving"] for a in g]==list(range(len(g))) and len(g)<=5 and
            all(a["status"]=="REJECTED" for a in g[:-1]) and g[-1]["status"]=="ACCEPTED"
            for g in groups.values()) and len(groups)==len(accepted)-1)
    budget_ok = bool(chain and attempt_bound and groups_ok and
                     0<out["calls"]<=10000 and 0<=out["guard_denials"]<=len(attempts)
                     and 0<len(accepted)-1<=128 and len(attempts)<=128*5)
    numerical_receipt_ok = bool(len(z) and np.all(np.isfinite(z)) and np.all(np.isfinite(t))
       and np.all(z>=np.asarray(lo)) and np.all(z<=np.asarray(hi))
       and all(a["rank"]==n and np.isfinite(a["smallest_singular"]) and
               a["smallest_singular"]>=1e-8 for a in accepted)
       and np.all(np.abs(np.linalg.norm(t,axis=1)-1)<=1e-12)
       and t[0,0]>0 and np.all(np.sum(t[1:]*t[:-1],axis=1)>1e-12))
    gates = {"target": out["status"] == "TARGET_REACHED",
             "first_target": bool(len(z)>1 and z[-1,0]>=target and np.all(z[:-1,0]<target)),
             "budget_receipt": budget_ok, "numerical_receipt": numerical_receipt_ok,
             "monotone_x": bool(len(z)>1 and np.all(np.diff(z[:, 0])>0)),
             "curve": curve_error is not None and curve_error <= 1e-8,
             "projected": name != "S" or projected_error is not None and projected_error <= 1e-10,
             "true_fold_sides": bool(len(z) and np.any(z[:, 0]<fold[0]) and np.any(z[:, 0]>fold[0])),
             "turn": turn, "event": error is not None and error <= 2*h*h,
             "residual_arc": bool(accepted and all(a["residual"]<=1e-10 and
                 (a["arc_error"] is None or a["arc_error"]<=1e-10) for a in accepted))}
    return {"name": name, "h": h, "path": out, "curve_error": curve_error,
            "projected_error": projected_error, "event": event, "event_error": error,
            "gates": gates, "pass": all(gates.values())}


def controls():
    state = np.array([.4])
    def base(w,k):
        return w+(w-.4)**2+k
    calls = []
    evidence = {"raise_checks": [], "continuation_checks": [], "root_diagnostics": []}
    def off(w,k):
        calls.append(1)
        return base(w,k)+.1
    def raises(fn, match=None):
        try:
            fn()
        except ValueError as exc:
            evidence["raise_checks"].append({"reason":str(exc),"expected_contains":match})
            return match is None or match in str(exc)
        evidence["raise_checks"].append({"reason":"NO_EXCEPTION","expected_contains":match})
        return False
    def diag(f, w=state, **kwargs):
        d = map_fold_diagnostics(f,w,0.,**kwargs)[0]
        evidence["root_diagnostics"].append({"fold_supported":bool(d.fold_supported),"eigenvalue":[float(d.eigenvalue.real),float(d.eigenvalue.imag)],"transversality":d.transversality,"curvature":d.curvature,"spectral_residual":d.residual})
        return d
    tests = {}
    tests["01_off_root"] = raises(lambda:diag(off),"not a fixed point") and len(calls)==1
    d = diag(base)
    tests["02_true_fold"] = bool(d.fold_supported and abs(d.transversality+1)<1e-5
                                  and abs(d.curvature+2)<1e-4)
    tests["03_zero_curvature"] = not diag(lambda w,k:w+(w-.4)**3+k).fold_supported
    tests["04_zero_transversal"] = not diag(lambda w,k:w+(w-.4)**2+k*k).fold_supported
    tests["05_multiple_modes"] = not diag(base,np.array([.4,.4])).fold_supported
    def run(cfg=S, **kwargs):
        f, seed, lo, hi, target = cfg
        r = follow_branch(f,seed,lo,hi,.02,target,**kwargs)
        evidence["continuation_checks"].append(r)
        return r
    tests["06_nan_seed"] = raises(lambda:run((scalar,[math.nan,9/8],S[2],S[3],S[4])))
    tests["07_off_seed"] = run((scalar,[1/8,1.2],S[2],S[3],S[4]))["reason"]=="NOT_FIXED_POINT"
    tests["08_nonfinite_callback"] = run((lambda w,k:np.array([np.nan]),*S[1:]))["reason"]=="CALLBACK_EXCEPTION_OR_NONFINITE"
    tests["09_shape_callback"] = run((lambda w,k:np.zeros(2),*S[1:]))["reason"]=="CALLBACK_SHAPE"
    tests["10_stencil_domain"] = run((scalar,S[1],[1/8-5e-7,.75],S[3],S[4]))["reason"]=="DOMAIN"
    tests["11_seed_guard_edge"] = run((scalar,S[1],[1/8,.75],S[3],S[4]))["reason"]=="DOMAIN"
    tests["12_newton_config"] = raises(lambda:run(max_newton=0))
    tests["13_step_budget"] = run(max_accepted=1)["reason"]=="ACCEPTED_STEP_BUDGET"
    tests["14_rank_deficient"] = run((lambda w,k:np.zeros(2),*V[1:]))["reason"]=="RANK"
    tests["15_negative_step"] = raises(lambda:follow_branch(*S[:4],-.02,S[4]))
    tests["16_bad_perturb_shape"] = raises(lambda:diag(lambda w,k:base(w,k) if np.array_equal(w,state) and k==0 else np.zeros(2)),"same shape")
    tests["17_bad_perturb_nonfinite"] = raises(lambda:diag(lambda w,k:base(w,k) if np.array_equal(w,state) and k==0 else np.array([np.nan])))
    tests["18_bad_parameter_step"] = raises(lambda:diag(base,parameter_step=0.))
    tests["19_bad_state_step"] = raises(lambda:diag(base,state_step=math.inf))
    tests["20_bad_root_tol"] = raises(lambda:diag(base,root_tol=0.))
    tests["21_unrepresentable_state_step"] = raises(lambda:diag(base,state_step=1e-30),"stencil")
    tests["22_unrepresentable_parameter_step"] = raises(lambda:map_fold_diagnostics(
        lambda w,k:w+(w-.4)**2+k-1.,state,1.,parameter_step=1e-30),"stencil")
    tests["23_nonreal_mode"] = not diag(lambda w,k: np.array([[1.,-.1],[.1,1.]])@w,
                                        np.zeros(2)).fold_supported
    tests["24_empty_state"] = raises(lambda:diag(base,np.array([])))
    tests["25_complex_state"] = raises(lambda:diag(base,np.array([.4+0j])))
    tests["26_complex_perturb"] = raises(lambda:diag(lambda w,k:base(w,k) if np.array_equal(w,state) and k==0 else np.array([.4+0j])))
    return {"checks":{k:bool(v) for k,v in tests.items()},"evidence":evidence}


@pytest.mark.parametrize("name,cfg", [("S",S),("V",V)])
@pytest.mark.parametrize("h",[.02,.04])
def test_frozen_path(name,cfg,h):
    receipt=path_receipt(name,cfg,h)
    print("WAITLAB_PATH_RECEIPT "+json.dumps(receipt,allow_nan=False))
    assert receipt["pass"],receipt


def test_frozen_controls():
    result=controls()
    print("WAITLAB_CONTROL_RECEIPT "+json.dumps(result,allow_nan=False))
    assert len(result["checks"])==26 and all(result["checks"].values()),result


if __name__=="__main__":
    # Optional private standalone receipt, no publication or historical regeneration.
    if len(sys.argv)!=2:
        raise SystemExit("usage: python test_continuation.py NEW_RECEIPT.json")
    output={"paths":[path_receipt(n,c,h) for n,c in [("S",S),("V",V)] for h in [.02,.04]],
            "controls":controls()}
    with Path(sys.argv[1]).open("x",encoding="utf-8") as fp:
        json.dump(output,fp,indent=2,allow_nan=False)
        fp.write("\n")
    if not all(r["pass"] for r in output["paths"]) or not all(output["controls"]["checks"].values()):
        raise SystemExit(1)
