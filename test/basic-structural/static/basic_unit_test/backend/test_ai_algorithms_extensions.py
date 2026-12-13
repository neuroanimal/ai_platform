"""Unit tests of the ai_algorithms extensions that need no downloaded model.

Genetic algorithm and crossover, knowledge base and knowledge graph, own DDPM,
own CNN, tabular Q-learning and PPO, data mining and resampling, text mining,
Optuna search, t-SNE / UMAP, PyOD detectors, the LLM translation backend and
spaCy / Morfeusz analysis. Each block skips when its library is missing.
"""
# pylint: disable=invalid-name,missing-function-docstring,import-outside-toplevel
import numpy as np
import pytest

AA = "ai_platform.backend.service_layer.ai_algorithms"


def _module(name):
    return pytest.importorskip(f"{AA}.{name}")


# ----------------------------------------------------------- genetic algorithm

def test_ga_minimises_rastrigin_with_every_real_crossover():
    pytest.importorskip("deap")
    ga = _module("evolutionary")

    def rastrigin(x):
        return 10 * len(x) + sum(v * v - 10 * np.cos(2 * np.pi * v) for v in x)

    for method in ga.CROSSOVERS:
        result = ga.GeneticAlgorithm(rastrigin, bounds=[(-5.12, 5.12)] * 3, generations=120,
                                     crossover_method=method, seed=1).run()
        assert result.best_fitness < 1.0, method  # global minimum 0 at the origin
        assert result.history_best[-1] <= result.history_best[0]


def test_ga_maximises_onemax_bits():
    pytest.importorskip("deap")
    ga = _module("evolutionary")
    result = ga.GeneticAlgorithm(sum, n_bits=30, minimize=False, generations=60, seed=0).run()
    assert result.best_fitness == 30 and set(result.best) == {1}


def test_crossover_keeps_genes_and_parents():
    pytest.importorskip("deap")
    ga = _module("evolutionary")
    a, b = [0] * 6, [1] * 6
    child_a, child_b = ga.crossover(a, b, "two_point")
    assert a == [0] * 6 and b == [1] * 6                      # parents untouched
    assert sorted(child_a + child_b) == [0] * 6 + [1] * 6     # genes exchanged, not invented
    with pytest.raises(ValueError):
        ga.GeneticAlgorithm(sum, n_bits=4, crossover_method="sbx")
    with pytest.raises(ValueError):
        ga.GeneticAlgorithm(sum)


# --------------------------------------------------- knowledge base and graph

def test_knowledge_base_forward_chaining_and_explanation():
    kn = _module("knowledge.knowledge_base")
    kb = kn.KnowledgeBase([("Jan", "parent", "Anna"), ("Anna", "parent", "Ola"),
                           ("Ola", "parent", "Ewa")])
    kb.add_rule([("?x", "parent", "?y")], ("?x", "ancestor", "?y"), "base")
    kb.add_rule([("?x", "parent", "?y"), ("?y", "ancestor", "?z")], ("?x", "ancestor", "?z"),
                "step")
    assert kb.infer() == 6
    assert kb.infer() == 0                                     # fixpoint reached
    assert [b["?who"] for b in kb.ask(("Jan", "ancestor", "?who"))] == ["Anna", "Ewa", "Ola"]
    assert kb.why("Jan", "ancestor", "Ewa")["rule"] == "step"
    assert kb.why("Jan", "parent", "Anna") is None             # told, not derived
    with pytest.raises(ValueError):
        kb.add_rule([("?x", "p", "?y")], ("?x", "q", "?z"))


def test_knowledge_graph_sparql_paths_and_round_trip(tmp_path):
    pytest.importorskip("rdflib")
    pytest.importorskip("networkx")
    kg = _module("knowledge.knowledge_graph")
    g = kg.KnowledgeGraph()
    g.add_triples([("Warszawa", "stolicaKraju", "Polska"), ("Kraków", "leżyW", "Polska"),
                   ("Polska", "członek", "UE")])
    g.add("Warszawa", "populacja", 1860000)
    assert g.objects("Warszawa", "populacja") == [1860000]
    assert g.query("SELECT ?m WHERE { ?m kg:leżyW kg:Polska }") == [{"m": "Kraków"}]
    assert g.shortest_path("Kraków", "UE") == ["Kraków", "Polska", "UE"]
    assert ("in", "stolicaKraju", "Warszawa") in g.neighbours("Polska")
    path = tmp_path / "kg.ttl"
    g.save(str(path))
    assert len(kg.KnowledgeGraph().load(str(path))) == 4


# ------------------------------------------------------------------ diffusion

def test_own_ddpm_learns_a_ring():
    pytest.importorskip("torch")
    gen = _module("generative.diffusion")
    rng = np.random.default_rng(0)
    angle = rng.uniform(0, 2 * np.pi, 2000)
    data = np.c_[np.cos(angle), np.sin(angle)] * 2 + rng.normal(0, 0.05, (2000, 2)) + [3, -1]
    model = gen.ToyDDPM(epochs=1500).fit(data)
    radius = np.linalg.norm(model.sample(1000) - [3, -1], axis=1)
    assert abs(radius.mean() - 2.0) < 0.15 and radius.std() < 0.3
    assert np.mean(model.loss_history_[-100:]) < model.loss_history_[0]
    with pytest.raises(RuntimeError):
        gen.ToyDDPM().sample(3)


# ------------------------------------------------------------------------- CNN

def test_cnn_classifies_digits():
    pytest.importorskip("torch")
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    dl = _module("deep_learning.cnn")
    X, y = load_digits(return_X_y=True)
    X_tr, X_te, y_tr, y_te = train_test_split(X.reshape(-1, 8, 8), y, random_state=0)
    model = dl.CNNClassifier(epochs=15).fit(X_tr, y_tr)
    assert model.score(X_te, y_te) > 0.95
    assert model.predict_proba(X_te[:3]).shape == (3, 10)
    assert model.get_params()["epochs"] == 15


@pytest.mark.parametrize("trainer", ["torch", "lightning"])
def test_cnn_trainers_reach_095_on_digits(trainer):
    pytest.importorskip("torch")
    if trainer == "lightning":
        pytest.importorskip("lightning")
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    dl = _module("deep_learning.cnn")
    X, y = load_digits(return_X_y=True)
    X_tr, X_te, y_tr, y_te = train_test_split(X.reshape(-1, 8, 8), y, random_state=0)
    model = dl.CNNClassifier(epochs=15, trainer=trainer).fit(X_tr, y_tr)
    assert model.score(X_te, y_te) > 0.95
    assert len(model.loss_history_) == 15
    assert model.get_params()["trainer"] == trainer


def test_cnn_rejects_unknown_trainer():
    dl = _module("deep_learning.cnn")
    with pytest.raises(ValueError):
        dl.CNNClassifier(trainer="keras")


def test_fastai_tabular_classifies_wine():
    pytest.importorskip("fastai")
    from sklearn.datasets import load_wine
    from sklearn.model_selection import train_test_split
    dl = _module("deep_learning.fastai_tabular")
    X, y = load_wine(return_X_y=True)
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, random_state=0, stratify=y)
    model = dl.FastaiTabularClassifier(epochs=30).fit(X_tr, y_tr)
    assert model.score(X_te, y_te) > 0.9
    assert model.predict_proba(X_te[:3]).shape == (3, 3)


# ------------------------------------------------------------------ RL

def test_q_learning_solves_frozen_lake():
    pytest.importorskip("gymnasium")
    rl = _module("reinforcement.reinforcement_learning")
    agent = rl.QLearningAgent("FrozenLake-v1", is_slippery=False)
    agent.train(2000)
    assert agent.evaluate(20) == (1.0, 0.0)
    assert agent.policy().shape == (16,)


def test_ppo_balances_cartpole():
    pytest.importorskip("stable_baselines3")
    rl = _module("reinforcement.reinforcement_learning")
    mean, _ = rl.DeepRLAgent("CartPole-v1", "PPO").train(20_000).evaluate(5)
    assert mean > 150  # random play scores about 20
    with pytest.raises(ValueError):
        rl.DeepRLAgent("CartPole-v1", "QWERTY")
    with pytest.raises(ValueError):
        rl.QLearningAgent("CartPole-v1")  # continuous observations


# ----------------------------------------------------------------- data mining

def test_association_rules_and_resampling():
    pytest.importorskip("mlxtend")
    pytest.importorskip("imblearn")
    dm = _module("data_mining").DataMining()
    tx = [["chleb", "masło", "mleko"], ["chleb", "masło"], ["piwo", "chipsy"],
          ["chleb", "masło", "dżem"], ["piwo", "chipsy", "chleb"]]
    for algorithm in ("apriori", "fpgrowth"):
        itemsets = dm.frequent_itemsets(tx, 0.4, algorithm)
        assert itemsets.iloc[0]["support"] == pytest.approx(0.8)
    rules = dm.association_rules(tx, 0.4, min_threshold=0.9)
    assert {(r.antecedent, r.consequent) for r in rules} >= {(("chipsy",), ("piwo",)),
                                                             (("masło",), ("chleb",))}
    assert all(r.confidence >= 0.9 for r in rules)
    from sklearn.datasets import make_classification
    X, y = make_classification(300, weights=[0.9, 0.1], random_state=0)
    _, y_res = dm.resample(X, y, "smote")
    assert np.bincount(y_res)[0] == np.bincount(y_res)[1]
    _, y_under = dm.resample(X, y, "random_under")
    assert len(y_under) == 2 * np.bincount(y).min()
    with pytest.raises(ValueError):
        dm.resample(X, y, "magic")


# ----------------------------------------------------------------- text mining

DOCS = ["Kot siedzi na macie. Kot lubi mleko.", "Pies biega po parku. Pies lubi kości.",
        "Kot i pies to zwierzęta domowe."]


def test_tokenize_keeps_polish_letters():
    tm = _module("text.text_mining")
    assert tm.tokenize("Zażółć gęślą jaźń, 2026!") == ["zażółć", "gęślą", "jaźń", "2026"]
    assert tm.tokenize("a kot i pies", stop_words=["pies"]) == ["kot"]


def test_tfidf_ngrams_similarity():
    pytest.importorskip("sklearn")
    tm = _module("text.text_mining").TextMining()
    assert tm.tfidf_top_terms(DOCS, top_n=1) [0][0][0] == "kot"
    assert ("kot siedzi", 1) in tm.ngram_counts(DOCS, 2)
    sim = tm.document_similarity(DOCS)
    assert sim.shape == (3, 3) and np.allclose(np.diag(sim), 1.0)


def test_lda_word2vec_yake():
    pytest.importorskip("gensim")
    pytest.importorskip("yake")
    tm = _module("text.text_mining").TextMining()
    result = tm.lda_topics(DOCS, n_topics=2, passes=5)
    assert len(result.topics) == 2 and len(result.document_topics) == 3
    assert result.coherence is not None
    w2v = tm.train_word2vec(DOCS, vector_size=10)
    assert w2v.wv["kot"].shape == (10,)
    keywords = tm.keywords(DOCS[0], top_n=3)
    assert keywords and all(0 < s <= 1 for _, s in keywords)
    with pytest.raises(ValueError):
        tm.keywords(DOCS[0], method="tfidf")


# ---------------------------------------- model selection and dimension reduction

def test_optuna_search_finds_a_good_svm():
    pytest.importorskip("optuna")
    from sklearn.datasets import make_classification
    sup = _module("supervised")
    X, y = make_classification(200, random_state=0)
    model = sup.SupervisedLearning().svm(X, y).model
    result = sup.optuna_search(model, {"svc__C": ("log", 0.01, 100.0),
                                       "svc__kernel": ["rbf", "linear"]},
                               X, y, n_trials=8, n_splits=3, random_state=0)
    assert result.best_score > 0.85 and len(result.cv_results["scores"]) == 8
    assert result.best_estimator.predict(X[:2]).shape == (2,)


def test_tsne_and_umap_keep_clusters_apart():
    pytest.importorskip("umap")
    from sklearn.datasets import make_blobs
    ul = _module("unsupervised.unsupervised_learning").UnsupervisedLearning()
    X, y = make_blobs(150, centers=2, n_features=10, random_state=0)
    for method in (ul.tsne, ul.umap):
        emb = method(X).transformed_data
        assert emb.shape == (150, 2)
        centres = [emb[y == k].mean(axis=0) for k in (0, 1)]
        spread = max(emb[y == k].std() for k in (0, 1))
        assert np.linalg.norm(centres[0] - centres[1]) > 2 * spread, method.__name__


# ----------------------------------------------------------------------- PyOD

@pytest.mark.parametrize("method", ["ecod", "copod", "knn", "lof", "iforest", "hbos"])
def test_pyod_detectors_find_planted_outliers(method):
    pytest.importorskip("pyod")
    ad = _module("anomaly_detection.anomaly_detection")
    rng = np.random.default_rng(0)
    data = np.r_[rng.normal(0, 1, (200, 2)), [[8, 8], [-7, 9], [9, -8]]]
    result = ad.AnomalyDetection().pyod_detector(data, method, contamination=0.02)
    assert {200, 201, 202} <= set(result.anomalies.tolist())
    assert result.anomaly_scores[200:].min() > np.median(result.anomaly_scores)


# --------------------------------------------- translation (LLM) and linguistics

def test_llm_translation_backend_uses_generate():
    tr = _module("text.translation")

    class Echo:  # pylint: disable=too-few-public-methods
        """Stands in for an LLM adapter."""
        prompts = []

        def generate(self, prompt, **_):
            self.prompts.append(prompt)
            return " tłumaczenie "

    llm = Echo()
    out = tr.Translator("llm", llm=llm).translate(["kot"], "pl", "en")
    assert out == ["tłumaczenie"] and "from Polish to English" in llm.prompts[0]
    assert tr.Translator("llm", llm=llm).translate("x", "pl", "pl") == ["x"]
    with pytest.raises(ValueError):
        tr.Translator("llm")
    assert tr.Translator().marian_model_for("en", "pl") == ("Helsinki-NLP/opus-mt-en-zlw",
                                                           ">>pol<<")


def test_spacy_and_morfeusz_analysis():
    spacy = pytest.importorskip("spacy")
    pytest.importorskip("morfeusz2")
    if not spacy.util.is_package("pl_core_news_sm"):
        pytest.skip("spaCy model pl_core_news_sm not installed")
    la = _module("text.linguistic").LinguisticAnalyzer()
    analysis = la.spacy_analyze("Ala ma kota. Jan Kowalski mieszka w Warszawie.")
    assert len(analysis.sentences) == 2
    lemmas = {t["text"]: t["lemma"] for t in analysis.tokens}
    assert lemmas["kota"] == "kot" and lemmas["ma"] == "mieć"
    assert {"Jan Kowalski", "Warszawie"} <= {e["text"] for e in analysis.entities}
    assert set(la.morfeusz_lemmas("mamy")) == {"mama", "mieć"}  # lexical ambiguity kept
