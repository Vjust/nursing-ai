import React, { useState, useRef, useEffect } from "react";
import "./RAG_Prompt.css";
import log from "loglevel";

interface Message {
  id: string;
  type: "user" | "assistant";
  content: string;
  timestamp: Date;
  sources?: Array<{ docText: string; source: string }>;
}

const RAG_Prompt = () => {
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  log.info("RAG_Prompt component mounted");

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async () => {
    if (!inputValue.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      type: "user",
      content: inputValue,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInputValue("");
    setLoading(true);

    try {
      const response = await fetch(
        `http://localhost:8000/get_rag?prompt=${encodeURIComponent(
          inputValue,
        )}`,
        {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
          },
        },
      );

      if (!response.ok) {
        throw new Error(`Network response was not ok: ${response.status}`);
      }

      const result = await response.json();
      const obj_array = result.objects;
      const processedResults = await processResponse(obj_array);

      let assistantContent =
        "I couldn't find any relevant information for your query. Please try rephrasing your question.";

      if (processedResults.length > 0) {
        // Combine all results into a single response
        assistantContent = processedResults
          .map((result, index) => `Result ${index + 1}:\n${result.docText}\n\n`)
          .join("");
      }

      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: "assistant",
        content: assistantContent,
        timestamp: new Date(),
        sources: processedResults,
      };

      setMessages((prev) => [...prev, assistantMessage]);
      log.info("Data fetched successfully:", result);
    } catch (error) {
      log.error("Error fetching data:", error);
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: "assistant",
        content:
          "Sorry, I encountered an error while processing your request. Please try again.",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const processResponse = async (obj_array: any[]) => {
    if (!obj_array || obj_array.length === 0) {
      return [];
    }

    const properties = obj_array.map(
      (obj: { properties: any }) => obj.properties,
    );
    const docTexts = properties.map((prop: { docText: any; source: any }) => ({
      docText: prop.docText,
      source: prop.source,
    }));
    const uniqueDocTexts: { [key: string]: string } = {};
    docTexts.forEach((item) => {
      if (!uniqueDocTexts[item.docText]) {
        uniqueDocTexts[item.docText] = item.source;
      }
    });

    const resultObjects = Object.keys(uniqueDocTexts).map((docText) => ({
      docText,
      source: uniqueDocTexts[docText],
    }));
    console.log(resultObjects);
    return resultObjects;
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  };

  const isValidUrl = (url: string) => {
    try {
      new URL(url);
      return true;
    } catch {
      return false;
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h1>Weaviate RAG Assistant</h1>
        <p>Ask me anything about your documents</p>
      </div>

      <div className="messages-container">
        {messages.length === 0 && (
          <div className="welcome-message">
            <div className="welcome-icon">🤖</div>
            <p>
              I can help you find information from your documents. Try asking me
              about:
            </p>
            <ul>
              <li>Fall prevention policies</li>
              <li>Patient assessment procedures</li>
              <li>Emergency department protocols</li>
              <li>Pediatric care guidelines</li>
            </ul>
          </div>
        )}

        {messages.map((message) => (
          <div key={message.id} className={`message ${message.type}`}>
            <div className="message-avatar">
              {message.type === "user" ? "👤" : "🤖"}
            </div>
            <div className="message-content">
              <div className="message-text">{message.content}</div>
              {message.sources && message.sources.length > 0 && (
                <div className="message-sources">
                  <h4>Sources:</h4>
                  {message.sources.map((source, index) => (
                    <div key={index} className="source-item">
                      {isValidUrl(source.source) ? (
                        <a
                          href={source.source}
                          target="_blank"
                          rel="noopener noreferrer"
                        >
                          📄 Source {index + 1}
                        </a>
                      ) : (
                        <span className="source-text">
                          📄 Source {index + 1}: {source.source}
                        </span>
                      )}
                    </div>
                  ))}
                </div>
              )}
              <div className="message-time">
                {formatTime(message.timestamp)}
              </div>
            </div>
          </div>
        ))}

        {loading && (
          <div className="message assistant">
            <div className="message-avatar">🤖</div>
            <div className="message-content">
              <div className="typing-indicator">
                <span></span>
                <span></span>
                <span></span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      <div className="input-container">
        <div className="input-wrapper">
          <textarea
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Type your message here..."
            rows={1}
            disabled={loading}
          />
          <button
            onClick={handleSendMessage}
            disabled={loading || !inputValue.trim()}
            className="send-button"
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
            >
              <path
                d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"
                fill="currentColor"
              />
            </svg>
          </button>
        </div>
      </div>
    </div>
  );
};

export default RAG_Prompt;
