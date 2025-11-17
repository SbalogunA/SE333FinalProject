# server.py - central bootstrap that registers tool modules with FastMCP
from fastmcp import FastMCP

mcp = FastMCP("Demo 🚀")

# Import tool modules and register their functions with `mcp`.
from tools import java_tools, maven_tools, git_tools, quality_tools, code_review

java_tools.register(mcp)
maven_tools.register(mcp)
git_tools.register(mcp)
quality_tools.register(mcp)
code_review.register(mcp)


if __name__ == "__main__":
    mcp.run(transport="sse")