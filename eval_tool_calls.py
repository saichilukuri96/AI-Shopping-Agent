from langsmith import evaluate,traceable , Client
from shopping_agent import agent
from dotenv import load_dotenv
from utils import cosine_similarity

load_dotenv()

@traceable
def target(inputs : dict) -> dict :
    question = inputs["question"]
    result = agent.invoke({"messages" :
                           [{"role" : "user" , "content" : question}]})
    # Get final answer
    answer = result["messages"][-1].content
    #Collect tool calls
    tool_calls = []
    for message in result["messages"] :
        if hasattr(message,"tool_calls") and message.tool_calls:
            for tool_call in message.tool_calls:
                tool_calls.append({
                    "name" : tool_call["name"],
                    "args" : tool_call["args"]
                })
    return {
        "answer" : answer,
        "tool_calls" :tool_calls
    }
#-------------------------
# Create LangSmith dataset
#-------------------------
client = Client()

dataset_name = "shopping_tool_call_eval"

if not client.has_dataset(dataset_name=dataset_name):
    client.create_dataset(dataset_name=dataset_name)

    client.create_examples(
        dataset_name=dataset_name,
        examples=[
            {
                "inputs": {
                    "question": "I want organic honey under $20"
                },
                "outputs": {
                    "tool": "search_products",
                    "args": {
                        "query": "honey",
                        "is_organic": True,
                        "max_price": 20
                    }
                }
            },
            {
                "inputs": {
                    "question": "Find Olive oil under $15"
                },
                "outputs": {
                    "tool": "search_products",
                    "args": {
                        "query": "olive oil",
                        "is_organic": None,
                        "max_price": 15
                    }
                }
            },
            {
                "inputs": {
                    "question": "Show me organic almonds"
                },
                "outputs": {
                    "tool": "search_products",
                    "args": {
                        "query": "almonds",
                        "is_organic": True,
                        "max_price": None
                    }
                }
            }
        ],
    )

def tool_call_accuracy(example, run):

    expected = example.outputs
    actual_tool_calls = run.outputs.get("tool_calls",[])

    for tool_call in actual_tool_calls:

        if tool_call["name"] != expected["tool"]:
            continue

        actual_args = tool_call["args"]
        expected_args = expected["args"]

        # Compare query using cosine similarity
        query_similarity = cosine_similarity(
            actual_args.get("query", ""),
            expected_args.get("query", "")
        )

        # Exact comparisons for structured arguments
        organic_match = (
            actual_args.get("is_organic")
            == expected_args.get("is_organic")
        )

        price_match = (
            actual_args.get("max_price")
            == expected_args.get("max_price")
        )

        if (
            query_similarity >= 0.8
            and organic_match
            and price_match
        ):
            return {
                "key": "tool_call_accuracy",
                "score": 1.0
            }

    return {
        "key": "tool_call_accuracy",
        "score": 0.0
    }

evaluate(
    target,
    client = client,
    data= dataset_name,
    evaluators=[tool_call_accuracy],
    experiment_prefix= "shopping_tool_call_accuracy"
)