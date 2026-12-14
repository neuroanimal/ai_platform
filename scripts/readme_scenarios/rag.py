from ai_platform.common.rag.native_rag_adapter import NativeRAGAdapter

rag = NativeRAGAdapter()            # also: llamaindex, langchain, haystack, txtai, lightrag, ...
rag.initialize({"top_k": 1})
rag.ingest([{"id": "cpi", "text": "CPI inflation measures the change in consumer prices."},
            {"id": "fx", "text": "The USD/PLN rate is the price of one dollar in zloty."}])
print([(s["document_id"], round(s["score"], 2)) for s in rag.query("What does CPI measure?")["sources"]])
