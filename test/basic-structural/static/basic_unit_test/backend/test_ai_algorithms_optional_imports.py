"""Optional dependencies of ai_algorithms are independent of each other.

A missing TensorFlow must not disable the scikit-learn methods of
UnsupervisedLearning, and a missing pgmpy must not disable build_dag (networkx).
Each case runs in a fresh interpreter in which the dependency is blocked
(``sys.modules[name] = None`` makes ``import name`` raise ImportError), so the
test process itself is not affected.
"""
# pylint: disable=missing-function-docstring
import subprocess
import sys
import textwrap

import pytest

pytest.importorskip("sklearn")
pytest.importorskip("networkx")


def _run(code: str) -> str:
    result = subprocess.run([sys.executable, "-c", textwrap.dedent(code)], capture_output=True,
                            text=True, timeout=300, check=False,
                            env={"TF_CPP_MIN_LOG_LEVEL": "3", "PATH": "/usr/bin:/bin"})
    assert result.returncode == 0, result.stderr[-2000:]
    return result.stdout.strip().splitlines()[-1]


def test_sklearn_methods_work_without_tensorflow():
    out = _run("""
        import sys
        sys.modules["tensorflow"] = None
        import numpy as np
        from ai_platform.backend.service_layer.ai_algorithms.unsupervised import unsupervised_learning as u
        X = np.random.default_rng(0).normal(size=(30, 4))
        ul = u.UnsupervisedLearning()
        ok = [ul.pca(X, n_components=2).transformed_data.shape == (30, 2),
              ul.ica(X, n_components=2, random_state=0).transformed_data.shape == (30, 2),
              ul.svd(X, n_components=2).transformed_data.shape == (30, 2),
              ul.kmeans(X, n_clusters=2, n_init=1).n_clusters == 2]
        try:
            ul.autoencoder(X)
            ae = "ran"
        except ImportError as exc:
            ae = str(exc)
        print(u.SKLEARN_AVAILABLE, u.TF_AVAILABLE, all(ok), ae)
    """)
    assert out == "True False True tensorflow required (pip install tensorflow)"


def test_build_dag_works_without_pgmpy():
    out = _run("""
        import sys
        sys.modules["pgmpy"] = None
        import numpy as np
        from ai_platform.backend.service_layer.ai_algorithms.explainable_ai import explainable_ai as e
        dag = e.ExplainableAI().build_dag(np.array([[0, 1], [0, 0]]), ["a", "b"])
        try:
            e.ExplainableAI().build_scm(np.zeros((3, 2)), ["a", "b"], [("a", "b")])
            scm = "ran"
        except ImportError as exc:
            scm = str(exc)
        print(e.NETWORKX_AVAILABLE, e.PGMPY_AVAILABLE, e.CAUSAL_AVAILABLE, dag.edges, scm)
    """)
    assert out == "True False False [('a', 'b')] pgmpy required (pip install pgmpy)"


def test_import_ai_algorithms_is_lazy_and_silent():
    out = _run("""
        import sys
        import warnings
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            import ai_platform.backend.service_layer.ai_algorithms  # noqa: F401
            from ai_platform.backend.service_layer.ai_algorithms.explainable_ai import explainable_ai  # noqa: F401
        heavy = [m for m in ("torch", "pgmpy", "shap", "lime", "tensorflow", "networkx")
                 if m in sys.modules]
        future = [w for w in caught if issubclass(w.category, FutureWarning)]
        print(heavy, len(future))
    """)
    assert out == "[] 0"
