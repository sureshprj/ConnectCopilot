
from dotenv import load_dotenv
from langchain_groq import ChatGroq
import os

# Load API key
load_dotenv()
llm_model = ChatGroq(model_name="openai/gpt-oss-120b", api_key=os.getenv("GROQ_API_KEY"))

llm_model_for_structured = ChatGroq(
    model_name="llama-3.3-70b-versatile",  
    tool_choice="none", 
    api_key=os.getenv("GROQ_API_KEY"))
