from langchain.tools import ToolRuntime, tool
from langgraph.types import Command,interrupt


@tool()
def ask_user(question:str)->str:
    """ To get the input/confirmation from the user
        args: question: str
        return userinput str
    """
    print("invoking interrupt") # this will be called on re-invoking
    userinput = interrupt({
        "question": question
    
    })
    print(f"Got user input: {userinput}")
    return userinput