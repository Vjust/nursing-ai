import React, { useState, useEffect } from "react";
import { ThemeProvider } from "styled-components";
import Layout from "./components/Layout";
import { GlobalStyles } from "./styles/GlobalStyles";
import { theme } from "./styles/theme";
import { Message, RecentSearch, AppState } from "./types";
import { generateId, processMessage, getCitations } from "./utils";

const API_HOST =
  window.location.hostname === "localhost"
    ? "http://localhost:8000" // local backend
    : window.location.origin; // develoment, production backend

const App: React.FC = () => {
  // Initialize state from localStorage or use defaults
  const initialState: AppState = {
    messages: [],
    recentSearches: [],
    isSidebarCollapsed: window.innerWidth <= 992,
  };

  // Load state from localStorage if available
  const loadState = (): AppState => {
    try {
      const savedState = localStorage.getItem("gradyNurseChatState");
      if (savedState) {
        const parsedState = JSON.parse(savedState);

        // Convert string dates back to Date objects
        if (parsedState.messages) {
          parsedState.messages = parsedState.messages.map((msg: any) => ({
            ...msg,
            timestamp: new Date(msg.timestamp),
          }));
        }

        if (parsedState.recentSearches) {
          parsedState.recentSearches = parsedState.recentSearches.map(
            (search: any) => ({
              ...search,
              timestamp: new Date(search.timestamp),
            }),
          );
        }

        // Always start with an empty messages array to show the welcome message
        return {
          ...initialState,
          ...parsedState,
          messages: [], // Force empty messages to show welcome message
        };
      }
    } catch (error) {
      console.error("Error loading state from localStorage:", error);
    }

    return initialState;
  };

  const [state, setState] = useState<AppState>(loadState);
  const [loading, setLoading] = useState(false);

  // Fetch chat history from backend on initial load
  //implement once user auth is done
  useEffect(() => {
    // const fetchHistory = async () => {
    //   try {
    //     const response = await fetch(`${API_HOST}/api/conversations/user1`);
    //     const data = await response.json();
    //     if (data && Array.isArray(data.conversations)) {
    //       // Convert backend format to Message[]
    //       const messages: Message[] = data.conversations.map((item: any) => ({
    //         id: item.conversation_id || generateId(),
    //         conversation_id: item.conversation_id,
    //         text: item.question + (item.response ? `\n${item.response}` : ''),
    //         sender: 'user', // You may want to split user/assistant messages for better UI
    //         timestamp: new Date(item.timestamp)
    //       }));
    //       setState(prevState => ({
    //         ...prevState,
    //         messages
    //       }));
    //     }
    //   } catch (error) {
    //     console.error('Error fetching chat history:', error);
    //   }
    // };
    // fetchHistory();
  }, []);

  // Save state to localStorage whenever it changes
  useEffect(() => {
    try {
      localStorage.setItem("gradyNurseChatState", JSON.stringify(state));
    } catch (error) {
      console.error("Error saving state to localStorage:", error);
    }
  }, [state]);

  // Handle sending a message
  const handleSendMessage = async (text: string) => {
    setLoading(true);
    // Create user message
    const userMessage: Message = {
      id: generateId(),
      text,
      sender: "user",
      timestamp: new Date(),
    };

    // Add to messages
    setState((prevState) => ({
      ...prevState,
      messages: [...prevState.messages, userMessage],
    }));

    // Add to recent searches
    const newSearch: RecentSearch = {
      id: generateId(),
      text,
      timestamp: new Date(),
    };

    setState((prevState) => {
      // Remove duplicate if exists
      const filteredSearches = prevState.recentSearches.filter(
        (search) => search.text.toLowerCase() !== text.toLowerCase(),
      );

      // Add new search at the beginning
      const updatedSearches = [newSearch, ...filteredSearches].slice(0, 5);

      return {
        ...prevState,
        recentSearches: updatedSearches,
      };
    });

    // Prepare chat history for backend
    const chatHistory = state.messages.map((msg) => ({
      role: msg.sender === "user" ? "user" : "assistant",
      content: msg.text,
    }));

    try {
      const response = await fetch(`${API_HOST}/api/chat-claude`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: text,
          user_id: "user1",
          chat_history: [],
        }),
      });
      const data = await response.json();

      const systemMessage: Message = {
        id: generateId(),
        text: data.answer,
        sender: "system",
        timestamp: new Date(),
        citations: data.sources || [],
      };

      setState((prevState) => ({
        ...prevState,
        messages: [...prevState.messages, systemMessage],
      }));
    } catch (error) {
      // Optionally show error message in chat
      const errorMessage: Message = {
        id: generateId(),
        text: "Error: Unable to get response from server.",
        sender: "system",
        timestamp: new Date(),
      };
      setState((prevState) => ({
        ...prevState,
        messages: [...prevState.messages, errorMessage],
      }));
    } finally {
      setLoading(false);
    }
  };

  // Handle clearing the chat
  const handleClearChat = () => {
    setState((prevState) => ({
      ...prevState,
      messages: [],
      recentSearches: [],
    }));
    localStorage.removeItem("gradyNurseChatState");
  };

  // Handle toggling the sidebar
  const handleToggleSidebar = () => {
    setState((prevState) => ({
      ...prevState,
      isSidebarCollapsed: !prevState.isSidebarCollapsed,
    }));
  };

  // Handle clicking a quick link
  const handleQuickLinkClick = (query: string) => {
    handleSendMessage(query);
  };

  // Handle clicking a recent search
  const handleRecentSearchClick = (search: string) => {
    handleSendMessage(search);
  };

  return (
    <ThemeProvider theme={theme}>
      <GlobalStyles />
      <Layout
        messages={state.messages}
        recentSearches={state.recentSearches}
        isSidebarCollapsed={state.isSidebarCollapsed}
        sendMessage={handleSendMessage}
        clearChat={handleClearChat}
        toggleSidebar={handleToggleSidebar}
        handleQuickLinkClick={handleQuickLinkClick}
        handleRecentSearchClick={handleRecentSearchClick}
        loading={loading}
      />
    </ThemeProvider>
  );
};

export default App;
