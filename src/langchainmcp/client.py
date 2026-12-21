from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain.agents import create_agent
from langchain_groq import ChatGroq

from dotenv import load_dotenv

load_dotenv()

from pathlib import Path
import asyncio

async def main():
    client=MultiServerMCPClient(
        {
            "math":{
                "command":"python",
                "args": [str(Path(__file__).resolve().parent / "mathserver.py")],
                "transport": "stdio"
            },
            "weather":{
                "url": "http://localhost:8000/mcp",
                "transport": "streamable_http"
            }
        }
    )

    tools=await client.get_tools()
    model=ChatGroq(model="openai/gpt-oss-120b")
    agent=create_agent(
        model,
        tools
    )

    math_response= await agent.ainvoke(
        {"messages": [{"role": "user", "content": "what's (3 + 5) * 12?"}]}
    )
 
    math_response["messages"][-1].pretty_print()
    weather_response= await agent.ainvoke(
        {"messages": [{"role": "user", "content": "what's weather of nyc?"}]}
    )
 
    weather_response["messages"][-1].pretty_print()

asyncio.run(main())