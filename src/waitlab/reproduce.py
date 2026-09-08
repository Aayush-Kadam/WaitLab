import json
from pathlib import Path

import yaml

from .benchmark import BenchmarkModel, BenchmarkParameters
from .figures import save_benchmark_figure, save_heatmap
from .identification import estimate_response, generate_experiment, monte_carlo
from .operator import ComputationalSpecification, WaitingResponseModel


def main():
    root=Path(__file__).resolve().parents[2]; cfg=yaml.safe_load((root/"configs/default.yaml").read_text()); out=root/"artifacts"; out.mkdir(exist_ok=True)
    b=BenchmarkModel(BenchmarkParameters(**cfg["benchmark"])); save_benchmark_figure(b,out/"benchmark.png")
    m=WaitingResponseModel(ComputationalSpecification(**cfg["operator"])); w,meta=m.solve(); J=m.jacobian(w); save_heatmap(J,out/"true_J.png","True response matrix")
    Z,Y=generate_experiment(J,seed=cfg["seed"]); est=estimate_response(Z,Y,J); save_heatmap(est.estimated_J,out/"estimated_J.png","Estimated response matrix")
    summary={"label":"SYNTHETIC/COMPUTATIONAL - NOT EMPIRICAL VALIDATION","equilibria":b.equilibria(),"operator_solver":meta,"monte_carlo":monte_carlo(J,reps=10,seed=cfg["seed"])}
    (out/"summary.json").write_text(json.dumps(summary,indent=2)); print(out)


if __name__=="__main__": main()

