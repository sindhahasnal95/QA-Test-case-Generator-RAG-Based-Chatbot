from modules.llm_chat import ask_llm

question = "What is the difference between smoke testing and sanity testing?"

answer = ask_llm(question)

print("\nQuestion:", question)
print("\nAnswer:", answer)

