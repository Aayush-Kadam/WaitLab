"""Professor-facing WAITLAB interactive exhibit."""

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from waitlab.benchmark import BenchmarkModel, BenchmarkParameters
from waitlab.identification import (
    bootstrap_response,
    estimate_response,
    generate_experiment,
    low_rank,
)
from waitlab.operator import ComputationalSpecification, WaitingResponseModel
from waitlab.policy import cheapest_stabilizing, counterfactual
from waitlab.retention import cutoff, decompose
from waitlab.spectral import fold_diagnostics, spectrum

st.set_page_config(page_title="WAITLAB", page_icon=":material/science:", layout="wide")
st.title("WAITLAB", icon=":material/science:")
st.markdown("**Strategic delay, endogenous pool composition, and feedback instability in dynamic matching**")
st.caption("Interactive computational companion. Every estimate and counterfactual is synthetic/computational - not empirical validation.")

with st.sidebar:
    st.subheader("Professor demo", icon=":material/route:")
    st.markdown("1. Find the retention cutoff.\n2. Move feedback through the fold.\n3. Inspect the response operator.\n4. Recover synthetic J.\n5. Compare stabilizing policies.")
    st.caption("WAITLAB v1.0 research release")

tabs = st.tabs(["Mechanism", "Equilibrium lab", "Operator lab", "Experiment lab", "Policy lab"])

with tabs[0]:
    st.header("A marginal waiter changes mass and composition")
    st.write("Equation (7) holds strategies and continuation values fixed. Its sign is a direct effect, not a complete equilibrium response.")
    z = np.linspace(0, 1, 60)
    masses = np.exp(-((z - 0.55) / 0.24) ** 2)
    meeting = lambda mass: 0.5 * mass**0.5
    meeting_prime = lambda mass: 0.25 * mass**-0.5
    result = decompose(z, masses, lambda value: 0.2 + value**1.5, meeting, meeting_prime, lambda mass: 0.03)
    z_star = cutoff((0, 1), result.average_option, masses.sum(), lambda value: 0.2 + value**1.5, meeting, meeting_prime, lambda mass: 0.03)
    cols = st.columns(3)
    cols[0].metric("Pool mass N", f"{masses.sum():.2f}", border=True)
    cols[1].metric("Direct cutoff z*", f"{z_star:.3f}", border=True)
    cols[2].metric("Pool-average option", f"{result.average_option:.3f}", border=True)
    fig, axis = plt.subplots(figsize=(8, 4.2))
    axis.plot(z, result.thickness, label="Thickness")
    axis.plot(z, result.composition, label="Relative composition")
    axis.plot(z, result.congestion, label="Congestion")
    axis.plot(z, result.total, color="black", linewidth=2.2, label="Total direct effect")
    axis.axhline(0, color="0.5", linewidth=0.8)
    axis.axvline(z_star, color="#9c3d3d", linestyle="--", label="Cutoff z*")
    axis.set(xlabel="Retained partner type z", ylabel="Marginal waiting-payoff effect")
    axis.legend(frameon=False, ncol=2)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.caption("Below z*, retention is a direct strategic substitute; above z*, it is a direct complement in this state.")

with tabs[1]:
    st.header("Closed-form equilibrium and fold")
    st.write("This tab implements Equations (19)-(32). Stability refers only to the paper's stated scalar adjustment law.")
    controls = st.columns(3)
    alpha = controls[0].slider("Baseline delay cost alpha", 0.01, 0.5, 0.08, help="Higher alpha lowers the gross advantage of waiting.")
    eta = controls[1].slider("Composition feedback eta", 0.1, 3.0, 1.2, help="Higher eta strengthens the value of a favorable high-type share.")
    rho = controls[2].slider("Congestion sensitivity rho", 0.01, 0.5, 0.12, help="Higher rho raises stock-dependent waiting costs.")
    benchmark = BenchmarkModel(BenchmarkParameters(alpha=alpha, eta=eta, rho=rho))
    roots = benchmark.equilibria()
    regime = "Positive interior pair" if len([row for row in roots if row["kind"] == "interior"]) == 2 else "No feasible interior pair"
    cards = st.columns(4)
    cards[0].metric("Feedback eta", f"{eta:.3f}", border=True)
    cards[1].metric("Fold threshold eta*", f"{benchmark.threshold():.3f}", border=True)
    cards[2].metric("Fold state x*", f"{benchmark.fold_state():.3f}", border=True)
    cards[3].metric("Critical charge", f"{benchmark.critical_charge():.3f}", border=True)
    st.badge(regime, color="orange" if "pair" in regime.lower() and eta >= benchmark.threshold() else "blue")
    x = np.linspace(0, 1, 501)
    fig, axis = plt.subplots(figsize=(8, 4.2))
    axis.plot(x, benchmark.best_response(x), label="Best response")
    axis.plot(x, x, "k--", label="45-degree line")
    axis.set(xlabel="High-type waiting share x", ylabel="Best response")
    axis.legend(frameon=False)
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    st.dataframe(pd.DataFrame(roots), hide_index=True)

with tabs[2]:
    st.header("Waiting-response operator")
    st.write("The matrix is the numerical derivative of the full computational response map. Channel attribution is symmetric Shapley accounting and is not uniquely implied by Equation (13).")
    n_types = st.slider("Type bins", 5, 30, 12, help="Finite-dimensional discretization of the continuous type space.")
    model = WaitingResponseModel(ComputationalSpecification(n_types=n_types))
    waiting, solver = model.solve(require_convergence=True)
    J = model.jacobian(waiting)
    spectral = spectrum(J)
    diagnostics = fold_diagnostics(J)
    status = "Stable contraction" if diagnostics.contraction else "Not a contraction"
    cards = st.columns(4)
    cards[0].metric("Mean waiting", f"{waiting.mean():.3f}", border=True)
    cards[1].metric("Spectral radius", f"{spectral['spectral_radius']:.3f}", border=True)
    cards[2].metric("Fixed-point residual", f"{solver['residual']:.1e}", border=True)
    cards[3].metric("Type bins", n_types, border=True)
    st.badge(status, color="green" if diagnostics.contraction else "orange")
    fig, axis = plt.subplots(figsize=(7, 4.8))
    image = axis.imshow(J, cmap="coolwarm", aspect="auto")
    fig.colorbar(image, ax=axis, label="Local response")
    axis.set(xlabel="Retained type bin j", ylabel="Responding type bin i")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)
    with st.expander("Fold checklist", icon=":material/checklist:"):
        st.write(diagnostics)
        st.caption("A radius near or above one is not fold evidence. A fold additionally requires a simple real +1 mode, singularity, transversality, and nonzero curvature.")

with tabs[3]:
    st.header("Synthetic identification of J")
    st.warning("This is a controlled synthetic recovery exercise, not an estimate from observed market data.", icon=":material/warning:")
    observations = st.slider("Synthetic observations", 500, 10000, 2500, 500)
    Z, Y = generate_experiment(J, n=observations)
    estimate = estimate_response(Z, Y, J)
    rank = st.slider("Low-rank approximation", 1, min(8, n_types), 2)
    rmse = float(np.sqrt(np.mean((estimate.estimated_J - J) ** 2)))
    rank_rmse = float(np.sqrt(np.mean((low_rank(estimate.estimated_J, rank) - J) ** 2)))
    cards = st.columns(3)
    cards[0].metric("Full-matrix RMSE", f"{rmse:.4f}", border=True)
    cards[1].metric("Rank approximation RMSE", f"{rank_rmse:.4f}", border=True)
    cards[2].metric("Design condition", f"{estimate.condition_number:.2f}", border=True)
    if st.button("Run 100-draw bootstrap", icon=":material/play_arrow:"):
        boot = bootstrap_response(Z, Y, reps=100, baseline_J=J)
        st.write({"95% interval for matched real mode": boot["ci"], "real-mode fraction": boot["real_mode_fraction"]})

with tabs[4]:
    st.header("Computational policy comparison")
    st.write("These counterfactuals are conditional on the declared numerical primitives and cost weights. Stability restoration is not welfare optimality.")
    names = ["waiting_charge", "visibility_cap", "priority_adjustment", "coarser_disclosure", "targeted_intervention"]
    table = pd.DataFrame(counterfactual(WaitingResponseModel, model.s, names))
    st.dataframe(table, hide_index=True, column_config={"mean_waiting": st.column_config.NumberColumn(format="%.4f"), "pool_mass": st.column_config.NumberColumn(format="%.4f"), "spectral_radius": st.column_config.NumberColumn(format="%.4f")})
    if st.button("Search the policy grid", icon=":material/search:"):
        candidate = cheapest_stabilizing(WaitingResponseModel, model.s, names, grid=np.linspace(0, 0.8, 17))
        if candidate:
            st.success(f"Lowest declared-cost grid candidate: {candidate['policy']} at intensity {candidate['intensity']:.2f} (radius {candidate['spectral_radius']:.3f}).", icon=":material/check_circle:")
        else:
            st.warning("No tested policy reaches the requested stability margin on the current grid.")
