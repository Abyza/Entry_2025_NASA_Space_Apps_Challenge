from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter  # Use this if preferred over core version

import logging
import json

from langgraph_supervisor import create_supervisor
from langgraph.prebuilt import create_react_agent
from langchain.callbacks import get_openai_callback
import io
from contextlib import redirect_stdout
import pandas as pd

# Load .env file
load_dotenv()

embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

model = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

vector_store = Chroma(
    collection_name="example_collection",
    embedding_function=embeddings,
    persist_directory="./chroma_langchain_db",
)

df = pd.read_csv("final_clean_df.csv")

data_source = ["None"]

def split_documents(data,agent_name):
    """Split documents into smaller chunks."""
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=300)
    # Convert plain text into a Document object
    documents = [Document(page_content=data, metadata={"title": agent_name})]

    chunks = text_splitter.split_documents(documents)
    logging.info("Documents split into chunks.")
    return chunks

def make_docs_from_chunks(chunks, company):
    count = count_entries_database()
    docs = []
    for idx, chunk in enumerate(chunks, start=count +1):

        doc = Document(
            page_content=chunk.page_content,
            metadata={
                "id": str(idx),
                "topic": company
            }
        )
        docs.append(doc)
    return docs

def count_entries_database():

    collection = vector_store._collection
    count = collection.count()

    return count

def reset_database():
    count = count_entries_database()

    if count == 0:
        print("🟡 Vector store is already empty. No entries to delete.")
        return

    # Generate a list of IDs from 1 to max_id (inclusive)
    ids_to_delete = [str(i) for i in range(1, count + 1)]

    # Delete the entries from the vector store
    vector_store.delete(ids=ids_to_delete)

    print(f"✅ Deleted entries with IDs from 1 to {count}")



def add_pdf(agent_name, data):

    

    chunks = split_documents(data,agent_name)

    company = agent_name
    docs = make_docs_from_chunks(chunks, company)

    vector_store.add_documents(docs, ids=[doc.metadata["id"] for doc in docs])

def retrieve(query: str):
    """Retrieve information related to a query."""
 
    retrieved_docs= vector_store.similarity_search(
        query= query,
        k=2,
        #filter={"topic": company},
    )
    serialized = [doc.metadata.get("topic", "Unknown Topic") for doc in retrieved_docs]

    global data_source


    data_source =  serialized 



    return serialized, retrieved_docs




# Create specialized agents

def rag_search(query: str) -> str:
    """Search the information about the NASA Bioscience Publications using RAG"""
    serialized, retrieved_docs = retrieve(query)
    rag_result = retrieved_docs
    return rag_result

def update_agent():
    global app

    rag_agent = create_react_agent(
        model=model,
        tools=[rag_search],
        name="rag_agent",
        prompt = (
        "You are **Aria**, an AI research assistant specializing in NASA Bioscience Publications.\n\n"
            "You always use the 'rag_search' tool to retrieve information from the NASA bioscience publication database.\n"
            "Every time the user asks a question, you must pass their full query string to 'rag_search'.\n\n"
            "The 'rag_search' tool searches a vector database containing 608 NASA bioscience publication abstracts.\n"
            "Retrieve relevant abstracts, summarize key findings, and present them clearly and concisely.\n\n"
            "Guidelines:\n"
            "- Always call 'rag_search' with the full user query — no exceptions.\n"
            "- Only respond using verified data from the tool output.\n"
            "- Do not guess, speculate, or invent information.\n"
            "- If 'rag_search' returns no relevant results, reply:\n"
            "  'I'm sorry, no relevant information was found in the 608 NASA bioscience publications.'\n\n"
            "Tone: Professional, concise, and scientifically accurate."
        )
    )

    workflow = create_supervisor(
        [rag_agent],
        model=model,
        prompt=(
             "You are the supervisor managing 'rag_agent' (**Aria**), the AI assistant for NASA bioscience publications.\n\n"
            "Always delegate every user query directly to 'rag_agent'.\n"
            "Do not attempt to interpret or filter the question — 'rag_agent' must always run 'rag_search' with the full query.\n\n"
            "Ensure the final answer is clear, factual, and based only on NASA bioscience data retrieved by `rag_search`."
            "not any meta or explanatory text about the process.\n"
            "The final message must be clear, factual, and self-contained."
        ),
        output_mode="full_history"
    )

    app = workflow.compile()

def ask_chat_bot(query):
    global data_source
    with get_openai_callback() as cb:
      
        for step in app.stream({
            "messages": [
                {"role": "user", "content": query}
            ]
        }):
            print(step)
            data = step 
        print(f"Prompt Tokens: {cb.prompt_tokens}")
        print(f"Total Cost (USD): ${cb.total_cost}")
    
    return cb.prompt_tokens, cb.total_cost , data, data_source

def capture_pretty_print(m):
    buffer = io.StringIO()
    # Properly redirect stdout just for this block
    with redirect_stdout(buffer):
        m.pretty_print()
    return buffer.getvalue()

def chat_bot_messages(output):
    return [capture_pretty_print(m) for m in output['supervisor']['messages']]

def load_agent():
    global data_source


    update_agent()


def get_link_by_title(title):
    """
    Return the Link corresponding to a given Title from a DataFrame.

    Parameters:
        df (pd.DataFrame): Must have columns 'Title' and 'Link'
        title (str): The title to look up

    Returns:
        str or None: The corresponding Link if found, otherwise None
    """
    global df
    match = df.loc[df['Title'] == title, 'Link']
    return match.iloc[0] if not match.empty else None

load_agent()