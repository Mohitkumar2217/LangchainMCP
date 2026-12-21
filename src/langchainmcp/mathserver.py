from mcp.server.fastmcp import FastMCP

mcp=FastMCP("Math")

@mcp.tool()
def add(a:int, b:int)->int:
    """Add to numbers"""
    return a + b

@mcp.tool()
def multiple(a:int, b:int)->int:
    """Multiple two numbers"""
    return a * b

# The transport="Stdio" argument tells the server to:
# USe standard input/output (stdin/stdio) to receive and respond to tool function calls.
if __name__ == "__main__":
    mcp.run(transport="stdio")