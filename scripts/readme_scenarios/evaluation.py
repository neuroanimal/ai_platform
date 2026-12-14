from ai_platform.common.evaluation.native_evaluation_adapter import NativeEvaluationAdapter

ev = NativeEvaluationAdapter(); ev.initialize({})
res = ev.evaluate(["17 times 23 is 391.", "12%"], ["391", "12%"])
print({k: round(v, 3) for k, v in res["metrics"].items()})
