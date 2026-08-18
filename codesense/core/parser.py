import tree_sitter_python as tspython
from tree_sitter import Language, Parser

code_path = "E:\Github\CodeRAG\coderag\\api.py"
source_code = None

with open(code_path, "rb") as f:
    source_code = f.read()

def print_tree_custom(node, depth=0, ast_file = None):
    indent = "  " * depth
    
    # Extract the actual text from the source code for this node
    # We truncate it to 30 chars just to keep the output clean
    text = node.text.decode('utf8').replace('\n', '\\n')
    if len(text) > 30:
        text = text[:27] + "..."

    if ast_file:
        ast_file.write(f"{indent}node: '{node.type}' | text: '{text}' | range: {node.start_point} -> {node.end_point}\n")

    # Recursively visit all child nodes
    for child in node.children:
        print_tree_custom(child, depth + 1, ast_file)

py_language = Language(tspython.language())
parser = Parser(py_language)

tree = parser.parse(source_code)
root_node = tree.root_node


with open("ast.txt", "w", encoding="utf-8") as ast_file:
    # print("\n\n=== METHOD 2: Custom Formatted Tree ===")
    # This is the best way to understand how Tree-sitter breaks down the code
    print_tree_custom(root_node,0,ast_file)