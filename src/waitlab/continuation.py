"""Bounded local pseudo-arclength continuation; numerical evidence only."""
import numpy as np


class Rejected(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def follow_branch(residual, seed, lower, upper, step, target_x, *,
                  max_newton=12, max_halvings=4, max_accepted=128, max_calls=10000):
    """Follow one local curve. No root repair, clipping or global claims.

    Returns complete accepted prefix, attempt records and callback/guard counts.
    Seed includes parameter as last coordinate; max_accepted counts steps after seed.
    """
    def real(value):
        a = np.asarray(value)
        if a.dtype.kind not in "iuf" or not np.all(np.isfinite(a)):
            raise ValueError("finite real numeric inputs required")
        a = a.astype(float)
        if not np.all(np.isfinite(a)):
            raise ValueError("finite float required")
        return a

    seed, lower, upper = map(real, (seed, lower, upper))
    if (seed.ndim != 1 or seed.size < 2 or lower.shape != seed.shape
            or upper.shape != seed.shape or np.any(lower >= upper)):
        raise ValueError("invalid seed/domain dimensions")
    if np.ndim(step) or np.ndim(target_x):
        raise ValueError("scalar step and target required")
    step, target_x = float(real(step)), float(real(target_x))
    if not step > 0 or not lower[0] <= target_x <= upper[0] or target_x <= seed[0]:
        raise ValueError("positive step and forward target required")
    for v, lo, hi in [(max_newton, 1, 12), (max_halvings, 0, 4),
                      (max_accepted, 1, 128), (max_calls, 1, 10000)]:
        if type(v) is not int or not lo <= v <= hi:
            raise ValueError("invalid bounded budget")
    n = seed.size - 1
    tol, diff, rank_tol, condition_cap = 1e-10, 1e-6, 1e-8, 1e10
    out = {"status": "HOLD", "reason": None, "calls": 0, "guard_denials": 0,
           "accepted": [], "attempts": []}

    def evaluate(z):
        if (z.shape != seed.shape or not np.all(np.isfinite(z))
                or np.any(z < lower) or np.any(z > upper)):
            out["guard_denials"] += 1
            raise Rejected("DOMAIN")
        if out["calls"] >= max_calls:
            raise Rejected("CALL_BUDGET")
        out["calls"] += 1
        try:
            v = real(residual(z[:-1].copy(), float(z[-1])))
        except Exception as exc:
            raise Rejected("CALLBACK_EXCEPTION_OR_NONFINITE") from exc
        if v.shape != (n,):
            raise Rejected("CALLBACK_SHAPE")
        return v

    def derive(z):
        D = np.empty((n, n + 1))
        for j in range(n + 1):
            plus, minus = z.copy(), z.copy()
            plus[j] += diff
            minus[j] -= diff
            if not plus[j] > z[j] > minus[j]:
                raise Rejected("STENCIL_NOT_DISTINCT")
            D[:, j] = (evaluate(plus) - evaluate(minus)) / (plus[j] - minus[j])
        if not np.all(np.isfinite(D)):
            raise Rejected("DERIVATIVE_NONFINITE")
        return D

    def tangent(D, previous=None):
        try:
            _, singular, vh = np.linalg.svd(D, full_matrices=True)
        except np.linalg.LinAlgError as exc:
            raise Rejected("SVD_FAILURE") from exc
        if not np.all(np.isfinite(singular)):
            raise Rejected("SVD_NONFINITE")
        rank = int(np.count_nonzero(singular >= rank_tol))
        if rank != n:
            raise Rejected("RANK")
        t = vh[-1].copy()
        norm = float(np.linalg.norm(t))
        if not np.all(np.isfinite(t)) or not np.isfinite(norm) or norm <= 0:
            raise Rejected("TANGENT")
        t /= norm
        orient = t[0] if previous is None else np.dot(t, previous)
        if not np.isfinite(orient) or abs(orient) <= 1e-12:
            raise Rejected("ORIENTATION")
        if orient < 0:
            t *= -1
        return t, rank, float(singular[-1])

    def correct(z, t, h, rec):
        pred = z + h * t
        w = pred.copy()
        for update in range(max_newton + 1):
            v = evaluate(w)
            arc = float(t @ (w - pred))
            r = float(np.max(np.abs(v)))
            rec["checks"].append({"updates": update, "residual": r, "arc_error": abs(arc) if np.isfinite(arc) else "NONFINITE",
                                  "condition": None})
            if not np.isfinite(arc):
                raise Rejected("ARC_NONFINITE")
            if r <= tol and abs(arc) <= tol:
                delta = w - z
                if float(delta @ t) <= 0 or np.linalg.norm(delta) > 2 * h:
                    raise Rejected("NONADVANCE_OR_BRANCH_JUMP")
                return w, r, abs(arc)
            if update == max_newton:
                raise Rejected("NEWTON_BUDGET")
            D = derive(w)
            # A trial rank failure is eligible for the frozen halving budget.
            tangent(D, t)
            mat = np.vstack((D, t))
            try:
                condition = float(np.linalg.cond(mat))
                rec["checks"][-1]["condition"] = condition if np.isfinite(condition) else "INF"
                if not np.isfinite(condition) or condition > condition_cap:
                    raise Rejected("CONDITION")
                dw = np.linalg.solve(mat, -np.r_[v, arc])
            except np.linalg.LinAlgError as exc:
                raise Rejected("LINEAR_SOLVE") from exc
            if not np.all(np.isfinite(dw)):
                raise Rejected("UPDATE_NONFINITE")
            w = w + dw
        raise Rejected("NEWTON_BUDGET")

    def accept(z, t, rank, smallest, r, arc):
        out["accepted"].append({"z": z.tolist(), "t": t.tolist(), "rank": rank,
                                "smallest_singular": smallest, "residual": r,
                                "arc_error": arc})

    try:
        v = evaluate(seed)
        r = float(np.max(np.abs(v)))
        if r > tol:
            raise Rejected("NOT_FIXED_POINT")
        z = seed.copy()
        t, rank, smallest = tangent(derive(z))
        accept(z, t, rank, smallest, r, None)
    except Rejected as exc:
        out["reason"] = exc.reason
        return out

    for idx in range(max_accepted):
        accepted = False
        for halve in range(max_halvings + 1):
            h = step / (2 ** halve)
            rec = {"step_index": idx, "halving": halve, "h": h, "checks": [],
                   "start_calls": out["calls"], "start_guard_denials": out["guard_denials"],
                   "status": None, "reason": None}
            out["attempts"].append(rec)
            try:
                w, r, arc = correct(z, t, h, rec)
            except Rejected as exc:
                rec.update(status="REJECTED", reason=exc.reason, end_calls=out["calls"],
                           end_guard_denials=out["guard_denials"])
                if exc.reason == "CALL_BUDGET":
                    out["reason"] = exc.reason
                    return out
                continue
            # Corrected point has passed residual/arc; tangent must also be valid.
            try:
                nt, rank, smallest = tangent(derive(w), t)
            except Rejected as exc:
                rec.update(status="TERMINAL_HOLD", reason=exc.reason, end_calls=out["calls"],
                           end_guard_denials=out["guard_denials"])
                out["reason"] = exc.reason
                return out
            rec.update(status="ACCEPTED", end_calls=out["calls"],
                       end_guard_denials=out["guard_denials"])
            z, t = w, nt
            accept(z, t, rank, smallest, r, arc)
            accepted = True
            break
        if not accepted:
            out["reason"] = "HALVING_BUDGET"
            return out
        if z[0] >= target_x:
            out.update(status="TARGET_REACHED", reason=None)
            return out
    out["reason"] = "ACCEPTED_STEP_BUDGET"
    return out


def first_turn_event(accepted):
    """First negative-to-positive parameter-tangent bracket only.

    Exact-zero candidate must lie between adjacent strict opposite signs (a
    run of zeros uses the first). No later, more favorable bracket search.
    """
    for i in range(1, len(accepted)):
        a, b = accepted[i - 1], accepted[i]
        ta, tb = a["t"][-1], b["t"][-1]
        if ta < 0 and tb > 0:
            weight = -ta / (tb - ta)
            z = (1 - weight) * np.array(a["z"]) + weight * np.array(b["z"])
            return {"kind": "INTERPOLATED", "indices": [i - 1, i], "z": z.tolist()}
        if ta < 0 and tb == 0:
            j = i + 1
            while j < len(accepted) and accepted[j]["t"][-1] == 0:
                j += 1
            if j < len(accepted) and accepted[j]["t"][-1] > 0:
                return {"kind": "EXACT_ZERO_TANGENT", "indices": [i - 1, i, j],
                        "z": b["z"]}
            return None
    return None
