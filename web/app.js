const conversationList = document.getElementById("conversation-list");
const messagesEl = document.getElementById("messages");
const welcomeEl = document.getElementById("welcome");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");
const modeSelect = document.getElementById("mode-select");
const sendButton = document.getElementById("send-button");
const scopeNotice = document.getElementById("scope-notice");
const toast = document.getElementById("toast");

let conversationId = null;
let sending = false;
let toastTimer;

function newId() {
  return crypto.randomUUID();
}

function showToast(message) {
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 5000);
}

function updateModeNotice() {
  scopeNotice.hidden = modeSelect.value !== "bug-bounty";
}

function clearChat() {
  conversationId = null;
  messagesEl.replaceChildren();
  welcomeEl.hidden = false;
  modeSelect.value = "general";
  updateModeNotice();
  renderConversationList();
  input.focus();
}

function addMessage(role, text) {
  welcomeEl.hidden = true;
  const row = document.createElement("article");
  row.className = `message ${role}`;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "Y" : "✦";
  avatar.setAttribute("aria-hidden", "true");
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  if (role === "assistant") {
    renderMarkdown(bubble, text);
  } else {
    const paragraph = document.createElement("p");
    paragraph.textContent = text;
    bubble.append(paragraph);
  }
  row.append(avatar, bubble);
  messagesEl.append(row);
  row.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

function escapeHtml(text) {
  return text.replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[char]);
}

function renderMarkdown(container, text) {
  const codeBlocks = [];
  let html = escapeHtml(text).replace(/```([^\n]*)\n([\s\S]*?)```/g, (_, language, code) => {
    const marker = `\u0000CODE${codeBlocks.length}\u0000`;
    codeBlocks.push(`<pre><code>${code}</code></pre>`);
    return marker;
  });
  html = html.replace(/`([^`\n]+)`/g, '<code class="inline">$1</code>');
  html = html.replace(/^### (.+)$/gm, "<h3>$1</h3>").replace(/^## (.+)$/gm, "<h2>$1</h2>");
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/\*(.+?)\*/g, "<em>$1</em>");
  html = html.replace(/(^|\n)([-*] .+(?:\n[-*] .+)*)/g, (_, before, items) =>
    `${before}<ul>${items.split("\n").map((item) => `<li>${item.slice(2)}</li>`).join("")}</ul>`);
  html = html.replace(/(^|\n)(\d+\. .+(?:\n\d+\. .+)*)/g, (_, before, items) =>
    `${before}<ol>${items.split("\n").map((item) => `<li>${item.replace(/^\d+\. /, "")}</li>`).join("")}</ol>`);
  html = html.split(/\n{2,}/).map((part) => {
    if (/^\u0000CODE\d+\u0000$/.test(part) || /^<(?:h[23]|ul|ol)>/.test(part)) return part;
    return part ? `<p>${part.replace(/\n/g, "<br>")}</p>` : "";
  }).join("");
  html = html.replace(/\u0000CODE(\d+)\u0000/g, (_, index) => codeBlocks[Number(index)]);
  container.innerHTML = html;
}

async function loadStatus() {
  const label = document.getElementById("provider-status");
  const dot = document.getElementById("status-dot");
  try {
    const response = await fetch("/api/status");
    const status = await response.json();
    label.textContent = status.configured ? `Ready · ${status.model}` : "Set up an AI provider";
    dot.classList.toggle("ready", status.configured);
    dot.classList.toggle("offline", !status.configured);
  } catch {
    label.textContent = "AI provider unavailable";
    dot.classList.add("offline");
  }
}

async function renderConversationList() {
  try {
    const response = await fetch("/api/conversations");
    if (!response.ok) throw new Error("Could not load conversation history.");
    const conversations = await response.json();
    conversationList.replaceChildren();
    conversations.forEach((item) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = `history-item${item.id === conversationId ? " active" : ""}`;
      button.textContent = item.title || "New conversation";
      button.title = button.textContent;
      button.addEventListener("click", () => openConversation(item.id));
      conversationList.append(button);
    });
  } catch (error) {
    showToast(error.message);
  }
}

async function openConversation(id) {
  try {
    const response = await fetch(`/api/conversations/${encodeURIComponent(id)}`);
    const conversation = await response.json();
    if (!response.ok) throw new Error(conversation.error || "Could not open conversation.");
    conversationId = conversation.id;
    modeSelect.value = conversation.mode;
    updateModeNotice();
    messagesEl.replaceChildren();
    welcomeEl.hidden = true;
    conversation.messages.forEach((message) => addMessage(message.role, message.content));
    renderConversationList();
  } catch (error) {
    showToast(error.message);
  }
}

async function sendMessage(text) {
  if (sending || !text.trim()) return;
  sending = true;
  sendButton.disabled = true;
  input.disabled = true;
  if (!conversationId) conversationId = newId();
  addMessage("user", text.trim());
  const typing = document.createElement("div");
  typing.className = "typing";
  typing.textContent = "Thinking…";
  messagesEl.append(typing);
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        conversation_id: conversationId,
        mode: modeSelect.value,
        message: text.trim(),
      }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "The assistant request failed.");
    typing.remove();
    addMessage("assistant", result.answer);
    await renderConversationList();
  } catch (error) {
    typing.remove();
    showToast(error.message);
    addMessage("assistant", "I couldn't complete that request. Your message was not saved; check the provider setup and try again.");
  } finally {
    sending = false;
    sendButton.disabled = false;
    input.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value;
  input.value = "";
  input.style.height = "auto";
  sendMessage(text);
});
input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${Math.min(input.scrollHeight, 150)}px`;
});
input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});
modeSelect.addEventListener("change", updateModeNotice);
document.getElementById("new-chat").addEventListener("click", clearChat);
document.getElementById("mobile-menu").addEventListener("click", () => {
  document.getElementById("sidebar").classList.toggle("open");
});
document.querySelectorAll(".suggestion").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.dataset.prompt;
    modeSelect.value = button.dataset.mode;
    updateModeNotice();
    input.focus();
    input.style.height = "auto";
    input.style.height = `${Math.min(input.scrollHeight, 150)}px`;
  });
});

updateModeNotice();
loadStatus();
renderConversationList();
