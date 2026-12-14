from pydantic import BaseModel
from ai_platform.common.llm.structured_output import structured_output

class City(BaseModel):
    name: str
    country: str

# Instructor over Ollama's OpenAI-compatible endpoint; re-asks when validation fails
city = structured_output("http://127.0.0.1:11434", "qwen2.5:1.5b", City,
                         "Give the capital of Poland.", temperature=0)
print(city)
