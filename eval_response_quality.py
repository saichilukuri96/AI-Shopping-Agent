from langsmith import evaluate,traceable,Client
from langchain_groq import ChatGroq
from dotenv import  load_dotenv
from shopping_agent import agent
import json

load_dotenv()

@traceable
def target(inputs : dict) -> dict:
    question = inputs["question"]
    results = agent.invoke({"messages" : [{"role" :"user","content" : question}]})
    answer = results["messages"][-1].content
    return{
        "answer" : answer
    }

#------------
#Create the Judge
#--------------------

judge_llm = ChatGroq(model = "openai/gpt-oss-20b", temperature = 0)

#-------------
#Create a dataset
#-------------

client = Client()

dataset_name = "shopping_response_quality_eval"

if not client.has_dataset(dataset_name=dataset_name):
    client.create_dataset(dataset_name=dataset_name)

    client.create_examples(
        dataset_name=dataset_name,
        examples= [
            {
                "inputs" : {
                    "question" : "I want organic honey under $20"
                },
                "outputs" : {
                    "expected" : """
                    The response should show qualifying organic honey
                    products costing $20 or less.
                    It should use the required numbered-list format.
                    """
                }
            },
            {
                "inputs": {
                    "question": "Show me organic almonds"
                },
                "outputs": {
                    "expected": """
                    The response should show qualifying organic almond
                    products and use the required numbered-list format.
                    """
                }
            }
        ]
    )

def response_quality(example,run):
    
    question = example.inputs["question"] 
    
    expected = example.outputs["expected"]
    
    actual = run.outputs["answer"]
    
    judge_prompt   = f"""
You are evaluating a shopping assistant.

USER QUESTION:
{question}

EXPECTED BEHAVIOR:
{expected}

ASSISTANT RESPONSE:
{actual}

Evaluate the assistant on exactly three criteria.

1. RELEVANCE
Does the response directly answer the user's shopping request?

2. CORRECTNESS
Did the assistant provide the correct products and product information?

3. FORMAT COMPLIANCE
Did the assistant follow the required numbered-list format?

The shopping assistant is expected to use this format:

#. <name> (ID:<product_id>) — $<price> ★<rating> — <organic or non-organic>

Score each criterion from 0 to 1.

Return ONLY valid JSON:

{{
    "relevance": 0.0,
    "correctness": 0.0,
    "format_compliance": 0.0
}}
"""       
    result = judge_llm.invoke(judge_prompt)
    scores = json.loads(result.content)

    average_score  = (
        scores["relevance"]+scores["correctness"]+scores["format_compliance"] 
    )/3

    return {
        "key": "response_quality",
        "score": float(average_score),
        "comment": json.dumps(scores)
    }

evaluate(
    target,
    client=client,
    data = dataset_name,
    evaluators= [response_quality],
    experiment_prefix="shopping_response_quality"
)