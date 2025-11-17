# SE333 Final Project – Autonomous Testing Agent (MCP + Maven + JaCoCo)

This project implements an **AI-assisted testing agent** for a real-world Java Maven project (Apache Commons Lang).  
The agent is exposed as an **MCP (Model Context Protocol) server** and can:

- Analyze Java source code
- Generate JUnit test skeletons
- Run Maven tests and produce JaCoCo coverage reports
- Highlight low-coverage classes
- (Phase 3–5) Automate Git workflows and support creative extensions (spec-based test generation, code review)

---

# Installation & Configuration Guide
   
## Prerequisites

Java: JDK 17+ recommended (Java 25 works but some legacy tests in Commons Lang fail; see Troubleshooting).

Maven: 3.9+ on PATH (mvn -v should work).

Python: 3.10+ with pip.

Git: Installed and configured with your GitHub credentials (for Phase 3 automation).

---

# Python Environment Setup

From the project root (SE333FinalProject):

## Create and activate virtual environment (ensure fastmcp is installed)
> uv init
> 
> uv venv
> 
> .venv\Scripts\activate 

> uv pip install fastmcp

> python server.py


## Install MCP & HTTP client libraries
> python -m pip install fastmcp "mcp[cli]" httpx

## How to run tests and generate coverage

```powershell
# From the project root (SE333FinalProject)
cd codebase
mvn -U clean test 
# HTML report:
#   codebase/target/site/jacoco/index.html
```

# MCP Tools / API Documentation

All MCP tools are defined in the 'tools' folder. Below is the high-level documentation.

## Project Paths

In server.py:

>from pathlib import Path
> 
> PROJECT_ROOT = Path(__file__).parent / "codebase"
> 
> SRC_MAIN = PROJECT_ROOT / "src" / "main" / "java"
> 
> SRC_TEST = PROJECT_ROOT / "src" / "test" / "java"


Everything assumes:

> Maven project lives in codebase/
>
> Java source in codebase/src/main/java
> 
> Tests in codebase/src/test/java


# Recommended Workflow

## *The following instructions are to be done In VS Code*

Start MCP server

> cd SE333FinalProject
> 
> .venv\Scripts\Activate
> 
> python server.py


## Use the 'Chat' feature / MCP client:

> Call /run_maven_tests
>
> Call /read_jacoco → see low coverage classes
>
> Call /coverage_gaps → get prioritized suggestions

Generate tests:

> /generate_tests_for_class org.apache.commons.lang3.reflect.TypeUtils
>
> /generate_junit_test org.apache.commons.lang3.builder.StandardToStringStyle example

## This can be done in either VSCode or IntelliJ
Re-run coverage:

> cd codebase
> 
> mvn -U clean test jacoco:report

## Again, in VSCode, 'Chat' feature
Commit changes when coverage improves:

> /git_status
>
> /git_add_all
>
> /git_commit_with_coverage "improve reflect & builder tests"
>
> /git_push

Repeat as needed to close coverage gaps or expose bugs.

# Troubleshooting and Issues Encountered (FAQ)

## fastmcp or mcp[cli] cannot be imported

Make sure you’re in the virtual environment: 

> .venv\Scripts\Activate
>
> python -m pip install fastmcp "mcp[cli]" httpx
> 
> python -c "import fastmcp; print('OK')"


If import fastmcp fails, reinstall inside the venv.


## JaCoCo report is not generated

Make sure to run:

> cd codebase
> 
> mvn -U clean test jacoco:report

If you only run mvn test, the HTML JaCoCo report may not be generated.

Check for any Maven errors in the terminal.

Recall that the JaCoCo report can be found at:
> /codebase/target/site/index.html

## MCP tools don’t show up in VS Code 'Chat' feature
Confirm server is running:

> python server.py


Ensure your client is configured to connect to the MCP SSE endpoint shown in the server log (typically http://127.0.0.1:8000/sse).

If you changed server.py significantly, restart the server after edits.

# Baseline vs Improved Coverage (Phase 2)

## First JaCoCo Report
![First JaCoCO Coverage report](./Images/JacocoReport1.png)

### Overall instruction coverage %
    94% overall instructions coverage

### Overall branch coverage %
    90% overall branch coverage

### Lowest covered classes
    org.apache.commons.lang3.reflect
    org.apache.commons.lang3.builder

## Second JaCoCo Report (added extra tests)
> New test files were created under codebase/src/test/java (particularly targeting TypeUtils and StandardToStringStyle). After adding these tests, the coverage report was regenerated:

# Second JaCoCo Report
![Second JaCoCo Coverage Report](./Images/JacocoReport2.png)

## Improvements include:

### Increased instruction coverage in:
> org.apache.commons.lang3.reflect.TypeUtils
> 
> org.apache.commons.lang3.builder.StandardToStringStyle
> Additional paths/branches exercised (null handling, generics, edge case inputs).

The added test cases didn't affect the displayed overall coverage% of the instructions or branches. However, we see that the coverage of org.apache.commons.lang3.reflect, and specifically TypeUtils, improved.

Similarly, coverage in org.apache.commons.lang3.builder, and specifically StandardToStringStyle,  improved modestly.

> The instruction coverage of org.apache.commons.lang3.reflect improved by 3%, from 63% to 66%.
>
> The branch coverage of org.apache.commons.lang3.reflect improved by 2%, from 54% to 56%.

> The instruction coverage of org.apache.commons.lang3.builder improved by 2%, from 87% to 89%.
> 
> The branch coverage of org.apache.commons.lang3.builder improved by 1%, from 85% to 86%.
