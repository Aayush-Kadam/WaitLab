"""WAITLAB research engine. All generated evidence is synthetic/computational."""

from .benchmark import BenchmarkModel, BenchmarkParameters
from .operator import ComputationalSpecification, WaitingResponseModel

__all__ = ["BenchmarkModel", "BenchmarkParameters", "ComputationalSpecification", "WaitingResponseModel"]
try:
    from importlib.metadata import PackageNotFoundError, version

    __version__ = version("waitlab")
except PackageNotFoundError:  # pragma: no cover - source tree before installation
    __version__ = "0+unknown"
