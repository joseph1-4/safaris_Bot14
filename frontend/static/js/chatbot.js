(function () {
    const chatWidget = document.getElementById("chatWidget");
    const openChatBtn = document.getElementById("openChatBtn");
    const heroChatBtn = document.getElementById("heroChatBtn");
    const closeChatBtn = document.getElementById("closeChatBtn");
    const chatMessages = document.getElementById("chatMessages");
    const chatInput = document.getElementById("chatInput");
    const sendMsgBtn = document.getElementById("sendMsgBtn");

    function openChat() {
        chatWidget.classList.remove("hidden");
        chatInput.focus();
    }

    function closeChat() {
        chatWidget.classList.add("hidden");
    }

    openChatBtn.addEventListener("click", openChat);
    heroChatBtn.addEventListener("click", openChat);
    closeChatBtn.addEventListener("click", closeChat);

    function addMessage(text, sender) {
        const messageDiv = document.createElement("div");
        messageDiv.classList.add("message", sender);

        const avatarDiv = document.createElement("div");
        avatarDiv.classList.add("avatar");
        avatarDiv.innerHTML =
            sender === "user" ? '<i class="fas fa-user"></i>' : '<i class="fas fa-robot"></i>';

        const bubbleDiv = document.createElement("div");
        bubbleDiv.classList.add("bubble");
        bubbleDiv.textContent = text;

        messageDiv.appendChild(avatarDiv);
        messageDiv.appendChild(bubbleDiv);
        chatMessages.appendChild(messageDiv);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return messageDiv;
    }

    function addTypingIndicator() {
        const div = addMessage("...", "bot");
        div.classList.add("typing");
        return div;
    }

    async function fetchBotReply(message) {
        const response = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message }),
        });
        if (!response.ok) {
            const error = new Error(`Request failed with status ${response.status}`);
            error.status = response.status;
            throw error;
        }
        const data = await response.json();
        return data.response;
    }

    const MAX_MESSAGE_LENGTH = 500;

    const GENERIC_ERROR_MESSAGE =
        "I'm sorry, I couldn't reach the concierge desk just now. Please try again in a moment.";

    function errorMessageFor(status) {
        if (status === 422) {
            return "I'm sorry, that message couldn't be sent -- it may be too long (500 characters max) or empty. Please shorten it and try again.";
        }
        if (status === 429) {
            return "You're sending messages a little quickly for me to keep up! Please wait a moment and try again.";
        }
        return GENERIC_ERROR_MESSAGE;
    }

    async function sendUserMessage() {
        const text = chatInput.value.trim();
        if (text === "") return;

        addMessage(text, "user");
        chatInput.value = "";
        chatInput.focus();

        if (text.length > MAX_MESSAGE_LENGTH) {
            // Caught client-side so an over-length message never depends on
            // a network round trip to tell the guest what's wrong -- the
            // input also has maxlength=500, this is the defensive fallback.
            addMessage(errorMessageFor(422), "bot");
            return;
        }

        sendMsgBtn.disabled = true;

        const typingIndicator = addTypingIndicator();
        try {
            const reply = await fetchBotReply(text);
            typingIndicator.remove();
            addMessage(reply, "bot");
        } catch (error) {
            typingIndicator.remove();
            addMessage(errorMessageFor(error.status), "bot");
        } finally {
            sendMsgBtn.disabled = false;
        }
    }

    sendMsgBtn.addEventListener("click", sendUserMessage);
    chatInput.addEventListener("keypress", (event) => {
        if (event.key === "Enter") {
            event.preventDefault();
            sendUserMessage();
        }
    });
})();
