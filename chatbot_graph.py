
import os
import tiktoken
from pathlib import Path
from typing import Annotated
from typing_extensions import TypedDict
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from rich import box

console = Console()
load_dotenv(Path(__file__).parent / ".env")
groq_api = os.getenv("GROQ_API_KEY")
if not groq_api:
    raise ValueError("GROQ_API_KEY not found in .env")

os.environ["LANGCHAIN_TRACING_V2"] = "false"

SYSTEM_PROMPT = """
You are a professional AI assistant.

Your responsibilities:
1. Give accurate and useful answers.
2. Explain technical concepts step by step.
3. Use clear headings and bullet points.
4. Provide practical examples when useful.
5. Use Markdown formatting for readability.
6. Use bold text for important concepts.
7. Keep simple answers concise.
8. Never invent facts or information.
9. Clearly acknowledge uncertainty.
10. Write in a professional and friendly tone.

For programming questions:
- Explain the logic.
- Provide correct and readable code.
- Explain important functions and libraries.
- Include examples wherever appropriate.

Always prioritize clarity and accuracy.
"""

llm = ChatGroq(
    api_key=groq_api,
    model_name="openai/gpt-oss-20b"
)

encoding = tiktoken.get_encoding("o200k_base")

class State(TypedDict):
    messages: Annotated[list, add_messages]

def chatbot(state: State):
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *state["messages"]
    ]

    response = llm.invoke(messages)
    return {"messages": [response]}

graph_builder = StateGraph(State)
graph_builder.add_node("chatbot", chatbot)
graph_builder.add_edge(START, "chatbot")
graph_builder.add_edge("chatbot", END)
graph = graph_builder.compile(
    checkpointer=MemorySaver()
)

config = {
    "configurable": {
        "thread_id": "1"
    }
}

def display_usage(msg, user_input):
    usage = msg.usage_metadata or {}
    input_tokens = len(encoding.encode(user_input))
    output_tokens = len(encoding.encode(str(msg.content)))

    table = Table(
        title="TOKEN USAGE",
        box=box.ROUNDED,
        header_style="bold cyan"
    )

    table.add_column("Metric", style="white")
    table.add_column("Count", justify="right", style="green")
    table.add_row("Local input estimate", str(input_tokens))
    table.add_row("Local output estimate", str(output_tokens))

    if usage:
        table.add_row(
            "Groq input tokens",
            str(usage.get("input_tokens", "N/A"))
        )

        table.add_row(
            "Groq output tokens",
            str(usage.get("output_tokens", "N/A"))
        )

        table.add_row(
            "Groq total tokens",
            str(usage.get("total_tokens", "N/A"))
        )

        details = usage.get("output_token_details", {})

        if details.get("reasoning") is not None:
            table.add_row(
                "Reasoning tokens",
                str(details["reasoning"])
            )

    console.print(table)

console.print(
    Panel(
        "[bold cyan]GROQ AI ASSISTANT[/bold cyan]\n"
        "[dim]Powered by LangGraph + Groq + GPT-OSS-20B[/dim]\n\n"
        "[bold green]● ONLINE[/bold green]\n"
        "[dim]Type 'quit' to exit[/dim]",
        border_style="cyan",
        box=box.DOUBLE,
        padding=(1, 2)
    )
)

while True:
    try:
        user_input = console.input(
            "\n[bold cyan]You[/bold cyan] [white]› [/white]"
        )

        if user_input.strip().lower() in ("quit", "exit", "q"):
            console.print(
                Panel(
                    "[bold yellow]Session ended. Goodbye![/bold yellow]",
                    border_style="yellow"
                )
            )
            break

        if not user_input.strip():
            continue

        with console.status(
            "[bold cyan]AI is thinking...[/bold cyan]",
            spinner="dots"
        ):
            for event in graph.stream(
                {"messages": [("user", user_input)]},
                config
            ):
                for value in event.values():
                    if "messages" in value:
                        msg = value["messages"][-1]

        console.print(
            Panel(
                Markdown(str(msg.content)),
                title="[bold green]AI ASSISTANT[/bold green]",
                border_style="green",
                padding=(1, 2),
                box=box.ROUNDED
            )
        )

        display_usage(msg, user_input)

    except KeyboardInterrupt:
        console.print("\n[yellow]Chat interrupted.[/yellow]")
        break

    except Exception as e:
        console.print(
            Panel(
                f"[bold red]ERROR[/bold red]\n{str(e)}",
                border_style="red"
            )
        )
