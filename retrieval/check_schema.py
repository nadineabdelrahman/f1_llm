from retrieval.graph_client import run_query, close_driver


# 1. Check all node labels
print("\n===== NODE LABELS =====")

results = run_query("""
MATCH (n)
UNWIND labels(n) AS label
RETURN label, count(*) AS total
ORDER BY total DESC
""")

for row in results:
    print(row)


# 2. Check all relationship types
print("\n===== RELATIONSHIPS =====")

results = run_query("""
MATCH (a)-[r]->(b)
RETURN DISTINCT
    labels(a) AS From_Node,
    type(r) AS Relationship,
    labels(b) AS To_Node
""")

for row in results:
    print(row)


# 3. Check node properties
print("\n===== NODE PROPERTIES =====")

results = run_query("""
MATCH (n)
UNWIND labels(n) AS label
UNWIND keys(n) AS property
RETURN label, collect(DISTINCT property) AS Properties
ORDER BY label
""")

for row in results:
    print(row)


# 4. Check available seasons
print("\n===== AVAILABLE SEASONS =====")

results = run_query("""
MATCH (r:Race)
RETURN min(r.year) AS First_Season,
       max(r.year) AS Last_Season,
       count(r) AS Total_Races
""")

for row in results:
    print(row)


close_driver()