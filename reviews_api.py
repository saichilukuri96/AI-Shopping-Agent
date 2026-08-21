"""Reviews API - reads from the reviews table in store.db and returns
aggregated rating information for products"""

import os
import sqlite3

DBPATH = os.path.join(os.path.dirname(__file__),"store.db")

def get_product_rating(product_id : int)-> dict :
    """Return average rating and review count for a single product"""
    conn = sqlite3.connect(DBPATH)
    cursor = conn.cursor()
    cursor.execute(
        "select AVG(rating),count(*) from reviews where product_id = ?",(product_id,),)
    row = cursor.fetchone()
    conn.close()
    avg = round(row[0],2) if row and row[0] is not None else 0.0
    count = row[1] if row else 0.0
    return {"product_id" : product_id,"average_rating" : avg,"review_count" : count}

def get_ratings_for_products(product_ids : list[int]) -> dict :
    """Return rating for list of product too"""
    conn = sqlite3.connect(DBPATH)
    cursor = conn.cursor()
    placeholder = ",".join("?" * len(product_ids))
    cursor.execute(f"""select 
                   product_id,AVG(rating), count(*) from reviews where product_id IN ({placeholder}) 
                   group by product_id
                   """,
                   product_ids,
    )
    rows = cursor.fetchall()
    conn.close()
    ratings_map = {r[0] :{"average_rating" : round(r[1],2),"review_count" : r[2]} for r in rows}
    return [
        {
            "product_id" : pid,
            "average_rating" : ratings_map.get(pid,0).get("average_rating",0.0),
            "review_count" : ratings_map.get(pid,0).get("review_count",0),
        }
        for pid in product_ids
    ]

if __name__=="__main__":
    #single product
    result = get_product_rating(1)
    print("Single product rating:")
    print(f"  Product {result['product_id']}: {result['average_rating']} stars ({result['review_count']} reviews)")

    #multiple products
    print("\nBatch ratings:")
    results = get_ratings_for_products([1, 3, 5, 7])
    for r in results:
        print(f"  Product {r['product_id']}: {r['average_rating']} stars ({r['review_count']} reviews)")

