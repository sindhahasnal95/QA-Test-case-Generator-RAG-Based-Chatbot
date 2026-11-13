import os
from openai import OpenAI
from modules.semantic_cache import SemanticCache

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

cache = SemanticCache(
    embedding_provider="openai",
)


def ask_llm(question: str) -> str:
    if not question.strip():
        raise ValueError("Question cannot be empty.")

    # Step 1: Check semantic cache
    cached_answer = cache.find_answer(question)

    if cached_answer:
        print("✅ SEMANTIC CACHE HIT")
        print("🤖 LLM call skipped")
        return cached_answer

    print("❌ SEMANTIC CACHE MISS")
    print("🌐 Calling LLM API...")

    # Step 2: Call the LLM (Single call)
    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a Senior QA Test Engineer Assistant. "
                    "When the user provides any Acceptance Criteria (AC) or requirements, "
                    "dynamically generate Test Scenarios and Test Cases for each criterion.\n\n"
                    "STRICT FORMAT & CHARACTER LIMITS:\n"
                    "1. Test Scenario (<= 180 chars):\n"
                    "<MODULE_ABBR>_<FEATURE_ABBR>_<ID>_Verify <requirement> in <Feature/Form> for <Role> in <Portal/App>.\n"
                    "(Dynamically derive abbreviations from the input text and last 4 digits of ticket/radar ID if present.)\n\n"
                    "2. Test Steps (<= 350 chars, 3 to 6 numbered steps):\n"
                    "Test Steps\n"
                    "1. As a <Role>, login and navigate to <Portal/Module>.\n"
                    "2. Open the <Feature/Form>.\n"
                    "3. <Execute conditions/actions from the AC>.\n"
                    "4. Verify <expected behavior as per requirement>.\n\n"
                    "3. Expected Result (<= 180 chars):\n"
                    "Expected Result\n"
                    "<Expected outcome based on the AC>.\n\n"
                    "STYLE REFERENCE ONLY (Adapt dynamically to any new AC):\n"
                    "Test Scenario:\n"
                    "IM_USPRI_3152_Verify the updated help text under the Team member name field in the U.S. Permanent Residency Initiation webform for manager in People Support Portal.\n\n"
                    "Test Steps\n"
                    "1. As a Team Manager, login to ServiceNow and navigate to People Support Portal.\n"
                    "2. Search and open the U.S. Permanent Residency Initiation webform.\n"
                    "3. Verify the help text is displayed as per requirement under the 'Team member name' field."
                ),
            },
            {"role": "user", "content": question},
        ],
    )

    answer = response.choices[0].message.content or ""
    print("✅ LLM response received")

    # Step 3: Save response in the semantic cache
    if answer.strip():
        cache.save_answer(question, answer)
        print("💾 Question and answer saved to cache")

    return answer