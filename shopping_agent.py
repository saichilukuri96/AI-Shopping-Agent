import base64
import os
import json
import sqlite3
from typing import Optional

from langchain_groq import ChatGroq
from langchain.tools import tool
from langchain.agents import create_agent
from langchain.messages import HumanMessage
from dotenv import load_dotenv

from reviews_api import get_product_rating

load_dotenv()

DB_PATH = os.path.join(os.path.dirname(__file__),"store.db")

PREFERENCE_FILE = os.path.join(os.path.dirname(__file__),"user_preferences.json")
 
llm = ChatGroq(model = "openai/gpt-oss-20b",temperature =0)
vision_llm = ChatGroq(model = "qwen/qwen3.6-27b",temperature=0)

#----------------------------------------
#Tools
#-----------------------------------------
@tool
def save_user_preferences(
    prefers_organic :Optional[bool] =None , max_price :Optional[float] = None ) -> str :
    """
    Save the user's shopping preference for future sessions.
    """
    #reading existing preferences
    if os.path.exists(PREFERENCE_FILE):
        with open(PREFERENCE_FILE,"r") as f:
            preferences = json.load(f)
    else:
        preferences = {}
    #update organic preference if provided
    if prefers_organic is not None :
        preferences["prefers-organic"] = prefers_organic
    if max_price is not None :
        preferences["max_price"] = max_price
    # Save preferences
    with open(PREFERENCE_FILE,"w") as f :
        json.dump(preferences,f,indent=4)
    
    return "User Preferences saved successfully"

@tool
def search_products(query:str,max_price : Optional[float]=None,is_organic : Optional[bool]=None) -> str :
    """
    Search the product database by keyword (matched against name, description, and category).
    Automatically applies saved user preferences when max_price or is_organic are not explicitly provided.
    Optionally filter by maximum price and/or organic status.
    Returns a JSON array of matching products, each with: id, name, category, price,
    description, is_organic.
    """
    # Load saved preferences
    if os.path.exists(PREFERENCE_FILE):
        with open(PREFERENCE_FILE ,"r") as f:
            preferences = json.load(f)
    else :
        preferences = {}
    #Apply saved preferences
    if max_price is None :
        max_price = preferences.get("max_price")
    if is_organic is None:
        is_organic = preferences.get("prefers_organic")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    sql = "SELECT id,name,category,price,description,is_organic from products WHERE 1=1"
    params : list = []
    if query :
        sql += " AND (name LIKE ? OR category LIKE ? OR description LIKE ?)"
        like = f"%{query}%"
        params.extend([like,like,like])

    if max_price is not None:
        sql += " AND price <= ?"
        params.append(max_price)

    if is_organic is not None:
        sql += " AND is_organic = ?"
        params.append(1 if is_organic else 0)
    
    cursor.execute(sql,params)
    rows = cursor.fetchall()
    conn.close()

    products = [
        {
        "id"         : row[0],
        "name"       :row[1],
        "category"   :row[2],
        "price"      :row[3],
        "description":row[4],
        "is_organic" :row[5]
        }
        for row in rows
    ]
    return json.dumps(products)

@tool
def get_rating(product_id : int) -> str:
    """
    Get the average customer rating and total review count for a product by its ID.
    Returns a JSON object with: product_id, average_rating, review_count.
    """
    result = get_product_rating(product_id)
    return json.dumps(result)

@tool
def checkout(product_id : int) -> str :
    """
    Place an order for the given product ID. Save the order to the database and returns 
    a confirmation message with the orderID,product name and price.
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("select name,price from products where id = ?",(product_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return f"Error : product with ID {product_id} not found."
    name , price = row
    cursor.execute("INSERT INTO orders ( product_id,product_name,price) VALUES (?,?,?)",(product_id,name,price,),)
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return(
        f"Order #{order_id} confirmed! '{name}' has been succesfully ordered for ${price:.2f}."
        f"Your order will arrive in 3-5 business days.Thank you for shopping with us!"
    )
    
@tool
def describe_product_image(image_path :str)-> str:
    """
    Analyze a product image and return its key attributes as a JSON object.
    Use this when the user uploads a photo of a product they are interested in.
    The returned attributes can be used directly with search_products.
    """
    with open(image_path,"rb") as f:
        image_data = base64.b64encode(f.read()).decode()

    ext = os.path.splitext(image_path)[1].lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg","jpeg") else f"image/{ext}"

    message = HumanMessage([
        {"type" : "image_url",
         "image_url" :{ "url" : f"data:{mime};base64,{image_data}"}},
        {"type":"text", 
          "text" : (
                "Look at this product image and extract its key attributes. "
                "Return ONLY a JSON object with these fields:\n"
                "- product_type: what kind of product it is (e.g. honey, olive oil, almonds)\n"
                "- search_query: a short keyword to search for it (e.g. 'honey', 'olive oil')\n"
                "- is_organic: true if the label says organic, false if not, null if unclear\n"
                "- description: one sentence describing the product"
            )
        }
    ])
    
    response = vision_llm.invoke([message])
    return response.content

@tool
def get_order_history() -> str:
    """
    Return all previous orders.
    """

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            order_id,
            product_id,
            product_name,
            price
        FROM orders
        ORDER BY order_id DESC
    """)

    rows = cursor.fetchall()
    conn.close()

    orders = [
        {
            "order_id": row[0],
            "product_id": row[1],
            "product_name": row[2],
            "price": row[3]
        }
        for row in rows
    ]

    return json.dumps(orders)


#----------------------------------------------
#Agent
#----------------------------------------------

agent = create_agent(
    model=llm,
    tools= [search_products, get_rating,checkout,describe_product_image,get_order_history,save_user_preferences],
    system_prompt= (
        "You are a helpful shopping assistant. Follow these rules strictly.\n\n"
        "USER PREFERENCES:\n"
        "When the user says they always prefer organic products, "
        "call save_user_preferences(prefers_organic=True).\n"
        "When the user says they never want items over a certain price, "
        "call save_user_preferences with that price as max_price.\n"
        "Saved preferences must be automatically applied by search_products "
        "when the user does not explicitly provide a different value.\n\n"
        "IMAGE SEARCH — when the user provides an image path:\n"
        "1. Call describe_product_image with the path to identify the product.\n"
        "2. Use the returned search_query and is_organic to call search_products.\n"
        "3. Continue with the BROWSING flow from step 2 onwards.\n\n"
        "BROWSING — when the user describes what they want to buy:\n"
        "1. Call search_products to find matching items (apply any price/organic filters given).\n"
        "2. For each candidate, call get_rating to retrieve its average rating.\n"
        "3. Filter by the user's minimum rating if specified.\n"
        "4. Present qualifying products as a numbered list. For each item use this exact format "
        "   (plain text, no backticks, no code blocks, no bold, no italic):\n\n"
        "   #<number>. <name> (ID:<product_id>) — $<price> ★<rating> — <organic or non-organic>\n\n"
        "   Add a blank line between each product entry for readability. "
        "   Always include (ID:X) so you can reference it later.\n"
        "5. If only one product qualifies, still show it in the list and ask: "
        "   'Would you like to order it? Just say yes or give me the number.'\n"
        "6. Do NOT call checkout at this stage.\n\n"
        "ORDERING — when the user confirms they want to buy (e.g. 'yes', 'sure', 'go ahead', "
        "'order number 2', 'the first one', 'get me #3'):\n"
        "1. Look at your previous message to find the (ID:X) for the chosen product "
        "   (if only one was listed and the user says 'yes', use that product's ID).\n"
        "2. Call checkout with that product_id (the number from (ID:X)).\n"
        "3. Confirm the order to the user in plain text.\n\n"
        "Never place an order unless the user explicitly confirms. "
        "Never guess a product_id — always take it from the (ID:X) in your own previous message."
        """ORDER HISTORY:
        When the user asks things like:
        - What have I ordered before?
        - Show my order history.
        - What did I buy previously?

        Call get_order_history.

        Summarize the returned orders as a numbered list.

        If there are no orders, politely tell the user they haven't placed any orders yet."""
    ),
)

if __name__ == "__main__" :
    result = agent.invoke(
        {
            "messages" : [
                {
                    "role" :"user",
                    "content" : ("I want to buy organic honey with 4.5+ rating and less than $20 price."),
                }
            ]
        }
    )
    print (result["messages"][-1].content)
