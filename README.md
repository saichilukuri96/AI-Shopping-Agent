# 🛒 AI Shopping Agent

An AI-powered shopping assistant built to explore **LLMs, AI Agents, Tool Calling, Multimodal AI, User Preferences, Semantic Similarity, and LLM Evaluation**.

---

## 📖 About This Project

This project is part of my journey into **Machine Learning, Statistics, Generative AI, and AI Engineering**.

I wanted to go beyond simply using an LLM to generate text and understand how a real AI application works when an LLM needs to:

- Understand a user's request
- Decide which tool to use
- Interact with external data
- Remember user preferences
- Analyze product images
- Retrieve product information
- Perform actions such as checkout
- Evaluate the quality of its own responses

I used **Codebasics YouTube tutorials as a reference** while building this project. The tutorials provided the foundation and direction, while I worked through the implementation, debugging, experimentation, and evaluation in my own development environment.

My main goal was not only to make the application work, but to understand **what is happening behind the frameworks and why each component is needed**.

---

## 🎯 What I Wanted to Learn

Through this project, I explored:

- How LLM-powered AI Agents work
- How agents decide which tool to use
- How tool/function calling works
- How LLMs interact with databases
- How user preferences can be stored and reused
- How embeddings represent text as vectors
- How cosine similarity measures semantic similarity
- How multimodal AI can understand product images
- How to build an AI application with Streamlit
- How to trace AI applications using LangSmith
- How to evaluate agent tool calls
- How to evaluate AI-generated responses
- How an LLM can act as a judge for another LLM

---

# 🤖 What Is the AI Shopping Agent?

The application acts as an AI-powered shopping assistant that understands natural-language shopping requests.

For example:

> "I want organic honey under $20."

Instead of simply generating a response, the agent determines what action is required and can call the appropriate tool.

### Example workflow

```text
User
  │
  ▼
"I want organic honey under $20"
  │
  ▼
AI Shopping Agent
  │
  ▼
Understands the request
  │
  ▼
Selects search_products tool
  │
  ├── query = "honey"
  ├── is_organic = True
  └── max_price = 20
  │
  ▼
Search Product Database
  │
  ▼
Return Matching Products
  │
  ▼
Generate Final Response
```



# 🏗️ Project Architecture

                         USER
                           │
                           ▼
                    Streamlit App
                           │
                           ▼
                    Shopping Agent
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
   Search Products     Get Ratings       Checkout
          │                │                │
          ▼                ▼                ▼
      SQLite DB        Reviews Data     Orders Data
          │
          ▼
   User Preferences
                           │
                           ▼
                    Final Response

The application also supports multimodal product-image analysis:

Product Image
      │
      ▼
Vision Model
      │
      ▼
Extract Product Attributes
      │
      ▼
Product Search
      │
      ▼
Similar Products



## 🔧 Agent Tools

The shopping agent uses multiple tools to perform different tasks.

🔎 search_products()

Searches the product database based on user requirements such as:

Product name
Maximum price
Organic preference

⭐ get_rating()

Retrieves product rating information and review counts.

This allows the agent to provide product-rating information based on stored data rather than generating it.

🛍️ checkout()

Places an order after the required user confirmation.

This demonstrates how an AI agent can move beyond information retrieval and perform an application action.

🧠 save_user_preferences()

Stores user shopping preferences such as:

Organic preference
Maximum price

These preferences can be reused in future shopping requests.

📦 get_order_history()

Retrieves previous orders from the database so the assistant can answer questions about past purchases.

📷 describe_product_image()

Uses a vision model to analyze an uploaded product image and extract product attributes that can be used for product search.

🗄️ Database Integration

The project uses SQLite to store and retrieve application data.

The database is used for information such as:

Products
Product attributes
Reviews
Ratings
Orders


## 📊 AI Agent Evaluation

Building an AI Agent is only part of the problem.

A useful AI application also needs to be evaluated.

                    Shopping Agent
                          │
             ┌────────────┴────────────┐
             ▼                         ▼
      Tool Call Evaluation       Response Evaluation
    
## 🛡️ Input Guardrails

The application includes a basic shopping-related input guardrail.

Before sending a request to the agent, the application checks whether the request appears to be related to shopping.

The goal is to keep the assistant focused on its intended purpose.

This helped me understand that production AI applications require more than an LLM. They also need application-level controls and guardrails.
