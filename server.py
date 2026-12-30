import ast
import uuid
from pathlib import Path
from flask import Flask, render_template, request, jsonify

BACKEND = Path(__file__).parent / "chatbot_graph.py"  

tree = ast.parse(BACKEND.read_text(encoding="utf-8"))
tree.body = [node for node in tree.body if not isinstance(node, ast.While)]
backend = {"__file__": str(BACKEND), "__name__": "chatbot_backend"}
exec(compile(tree, str(BACKEND), "exec"), backend)

graph = backend["graph"]
app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Message is empty."}), 400

    thread_id = str(data.get("thread_id") or uuid.uuid4())
    try:
        result = graph.invoke(
            {"messages": [("user", message)]},
            {"configurable": {"thread_id": thread_id}},
        )
        msg = result["messages"][-1]
        return jsonify({"reply": str(msg.content), "usage": msg.usage_metadata or {}})
    except Exception as e:
        app.logger.exception(e)
        return jsonify({"error": "The assistant could not reply. Check the terminal."}), 500

if __name__ == "__main__":
    app.run()