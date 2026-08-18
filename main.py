from dotenv import load_dotenv
load_dotenv()
import tree_sitter_python as tspython
from tree_sitter import Language, Parser
import voyageai
import chromadb
from google import genai
from utils import store_in_json

# 1. Initialize the Tree-sitter parser with the Python grammar
PY_LANGUAGE = Language(tspython.language())
parser = Parser(PY_LANGUAGE)

vo = voyageai.Client()
chroma_client = chromadb.PersistentClient(path="./.codesense_vector_db")
llm = genai.Client()

collection = chroma_client.get_or_create_collection(name="my_local_codebase")

# 2. Our sample raw code (Normally, you would read this from a local .py file)
raw_code = """
import os

class DatabaseConnector:
    def __init__(self, uri):
        self.uri = uri

    def connect(self):
        print(f"Connecting to {self.uri}")
        return True

def fetch_user_data(user_id):
    # Fetches user from db
    return {"id": user_id, "name": "Alice"}
"""

# Tree-sitter operates on raw bytes, not standard strings
code_bytes = raw_code.encode('utf-8')
# print(code_bytes)

# 3. Parse the code into an Abstract Syntax Tree (AST)
tree = parser.parse(code_bytes)
file = open("main.py","r")
print(type(tree.root_node))

# 4. Helper function to find the name of the class or function
def get_node_name(node, code_bytes):
    for child in node.children:
        if child.type == 'identifier':
            return code_bytes[child.start_byte:child.end_byte].decode('utf-8')
    return "unknown"

# 5. The core extraction logic
def extract_chunks(node, code_bytes, chunks=None):
    if chunks is None:
        chunks = []

    # If the node is a class or a function, grab it!
    if node.type in ['class_definition', 'function_definition']:
        # Extract the exact byte range from the original code
        chunk_text = code_bytes[node.start_byte:node.end_byte].decode('utf-8')
        
        chunks.append({
            "type": node.type,
            "name": get_node_name(node, code_bytes),
            "text": chunk_text
        })

    # Recursively walk down the tree to find nested functions or methods inside classes
    for child in node.children:
        extract_chunks(child, code_bytes, chunks)

    return chunks

# 3. Our extracted chunks from the previous Tree-sitter script
# (Assuming `extracted_nodes` is the list of dictionaries we generated earlier)
# Example format: [{'type': 'function_definition', 'name': 'connect', 'text': 'def connect(self):...'}]

def embed_and_store(extracted_nodes, file_path="database_connector.py"):
    # Voyage AI can process batches of text, which is much faster and more efficient
    # than doing it one by one.
    texts_to_embed = [node['text'] for node in extracted_nodes]
    
    print(f"Sending {len(texts_to_embed)} chunks to Voyage AI for embedding...")
    
    # 4. Generate Embeddings using the voyage-code-2 model
    # This returns a list of vectors (lists of floats) corresponding to our texts
    result = vo.embed(texts_to_embed, model="voyage-code-3", input_type="document")
    embeddings = result.embeddings
    store_in_json(embeddings,"embed.json")
    
    # 5. Prepare the data for ChromaDB
    ids = []
    metadatas = []
    
    for i, node in enumerate(extracted_nodes):
        # Create a unique ID for each chunk (e.g., filepath_functionName)
        chunk_id = f"{file_path}_{node['name']}_{i}"
        ids.append(chunk_id)
        
        # Attach crucial metadata for filtering later
        metadatas.append({
            "file_path": file_path,
            "node_type": node['type'],
            "node_name": node['name']
        })

    # 6. Insert into the local Vector Database
    collection.add(
        ids=ids,
        embeddings=embeddings,
        documents=texts_to_embed, # Chroma stores the original text too!
        metadatas=metadatas
    )
    
    print(f"Successfully stored {len(ids)} vectors in local ChromaDB at ./.codesense_vector_db/")

def ask_codebase(user_query):
    print(f"\nThinking about: '{user_query}'...\n")

    # 4. Embed the user's question
    # Notice we use input_type="query" here!
    query_result = vo.embed(
        [user_query], 
        model="voyage-code-3", 
        input_type="query" 
    )
    query_vector = query_result.embeddings[0]

    # 5. Search the local vector database
    # We ask Chroma to find the 3 closest code chunks to our query vector
    search_results = collection.query(
        query_embeddings=[query_vector],
        n_results=3 
    )

    # 6. Extract the retrieved code and format it into a single string
    retrieved_chunks = search_results['documents'][0]
    retrieved_metadata = search_results['metadatas'][0]
    
    context_string = ""
    for i, code in enumerate(retrieved_chunks):
        file_name = retrieved_metadata[i]['file_path']
        func_name = retrieved_metadata[i]['node_name']
        context_string += f"\n--- File: {file_name} | Concept: {func_name} ---\n{code}\n"

    # 7. Construct the Prompt for Gemini
    # We strictly instruct the LLM to only use our provided code.
    system_prompt = f"""
    You are an expert developer assistant. Answer the user's question using ONLY the provided code snippets.
    If the answer is not in the snippets, say "I cannot find the answer in the provided codebase."
    Always cite the file names when explaining the code.

    CONTEXT ALONE:
    {context_string}
    """

    # 8. Generate the answer
    response = llm.models.generate_content(
        model = "gemini-3.5-flash",
        contents = system_prompt + "\nUSER QUESTION: " + user_query
    )

    return response.text

# 6. Execute the extraction starting from the very top of the file (the root node)
extracted_nodes = extract_chunks(tree.root_node, code_bytes)

# # 7. Print our perfectly preserved chunks
for i, node in enumerate(extracted_nodes):
    print(f"--- Chunk {i+1} | Type: {node['type']} | Name: {node['name']} ---")
    print(node['text'])
    print("\n")

# embed_and_store(extracted_nodes)

# question = "How does the DatabaseConnector connect to the database?"    
# answer = ask_codebase(question)
# print("🤖 AI DEVELOPER:\n")
# print(answer)