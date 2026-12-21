from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather")

@mcp.tool()
async def get_weather(location:str)->str:
    """Get the weather location."""
    return "It's always raining in California"

# Teh transport="streamable-http" argument tells the server to:
# create a server to function calls.
if __name__ == "__main__":
    mcp.run(transport="streamable-http")