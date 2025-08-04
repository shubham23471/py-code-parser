import tree_sitter_python as tspython  # precompiled Python grammar wheel
from tree_sitter import Language, Parser
from neo4j import GraphDatabase
import os

# tree = parser.parse(
#     bytes(
#         """
# def foo():
#     if bar:
#         baz()
# """,
#         "utf8"
#     )
# )

# print(tree, tree.root_node)

def parse_file(file_path):
    """
    Read a .py file, parse into AST, and return the root node + raw bytes.
    """
    with open(file_path, 'rb') as f:
        source_bytes = f.read()
    tree = parser.parse(source_bytes)
    return tree.root_node, source_bytes


def extract_nodes(node, source_bytes, collected, parent_id=None):
    """
    Recursively traverse AST, collect node metadata, and assign each node a unique ID.
    """
    node_id = f"{node.type}@{node.start_point[0]}:{node.start_point[1]}"
    snippet = source_bytes[node.start_byte:node.end_byte].decode('utf8', errors='ignore')
    collected.append({
        'id':         node_id,
        'type':       node.type,
        'start_line': node.start_point[0],
        'start_col':  node.start_point[1],
        'end_line':   node.end_point[0],
        'end_col':    node.end_point[1],
        # 'snippet':    snippet[:100],
        'snippet':    snippet[:],
        'parent_id':  parent_id
    })
    for child in node.children:
        extract_nodes(child, source_bytes, collected, parent_id=node_id)


def load_into_neo4j(nodes, file_path):
    """
    Create File and ASTNode nodes in Neo4j, with PARENT_OF relationships.
    """
    with driver.session() as session:
        # Ensure file node exists
        session.run(
            "MERGE (f:File {path: $path})", {'path': file_path}
        )
        # Create AST nodes and relationships
        for n in nodes:
            session.run(
                "MERGE (node:ASTNode {id: $id})\n"
                "SET node.type = $type, node.start_line = $sl, node.start_col = $sc,"
                " node.end_line = $el, node.end_col = $ec, node.snippet = $snip",
                {
                    'id':   n['id'],
                    'type': n['type'],
                    'sl':   n['start_line'], 'sc': n['start_col'],
                    'el':   n['end_line'],   'ec': n['end_col'],
                    'snip': n['snippet']
                }
            )
            # Link node to file
            session.run(
                "MATCH (f:File {path: $path}), (n:ASTNode {id: $id})"
                " MERGE (f)-[:CONTAINS]->(n)",
                {'path': file_path, 'id': n['id']}
            )
            # If parent exists, link parent -> child
            if n['parent_id']:
                session.run(
                    "MATCH (p:ASTNode {id: $pid}), (c:ASTNode {id: $cid})"
                    " MERGE (p)-[:PARENT_OF]->(c)",
                    {'pid': n['parent_id'], 'cid': n['id']}
                )


def main():
    """
    Walk through REPO_ROOT, parse each .py, collect AST, and load into Neo4j.
    """
    for root, _, files in os.walk(REPO_ROOT):
        for fname in files:
            if fname.endswith('.py'):
                path = os.path.join(root, fname)
                if path == "/home/shubham/opensource/flask-101/app/search.py":
                    root_node, source_bytes = parse_file(path)
                    all_nodes = []
                    extract_nodes(root_node, source_bytes, all_nodes)
                    print(f"{path} {"\t"} | len Node: {len(all_nodes)}")
                    print(all_nodes)
                # load_into_neo4j(all_nodes, path)
                break

if __name__ == '__main__':

    # -------- CONFIGURATION --------
    REPO_ROOT = '/home/shubham/opensource/flask-101'      # <-- Update to your repo

    NEO4J_URI      = 'bolt://localhost:7687'
    NEO4J_USER     = 'neo4j'
    NEO4J_PASSWORD = 'password'
    # -------------------------------
    # Initialize Neo4j driver
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    print(driver)

    PY_LANGUAGE = Language(tspython.language())
    parser = Parser(PY_LANGUAGE)
    print(parser.language)

    main()
