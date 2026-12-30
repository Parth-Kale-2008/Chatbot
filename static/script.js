const chat = document.getElementById("chat");
const form = document.getElementById("form");
const input = document.getElementById("input");
const send = document.getElementById("send");
const newChat = document.getElementById("newChat");

const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2);
let threadId = newId();

function addMessage(text, who) {
  const div = document.createElement("div");
  div.className = `msg ${who}`;
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;

  addMessage(message, "user");
  input.value = "";
  send.disabled = newChat.disabled = true;
  const bot = addMessage("AI is thinking...", "bot thinking");

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, thread_id: threadId })
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error);

    bot.innerHTML = DOMPurify.sanitize(marked.parse(data.reply));

    if (data.usage.total_tokens) {
      const usage = document.createElement("span");
      usage.className = "usage";
      usage.textContent = `Tokens: ${data.usage.input_tokens} in · ${data.usage.output_tokens} out · ${data.usage.total_tokens} total`;
      bot.appendChild(usage);
    }
  } catch (err) {
    bot.textContent = err.message || "Something went wrong.";
  } finally {
    bot.classList.remove("thinking");
    send.disabled = newChat.disabled = false;
    chat.scrollTop = chat.scrollHeight;
    input.focus();
  }
});

input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    form.requestSubmit();
  }
});

newChat.addEventListener("click", () => {
  threadId = newId();
  chat.innerHTML = "";
  input.focus();
});