import React, { useState, useEffect } from 'react';
import { ThemeProvider } from 'styled-components';
import Layout from './components/Layout';
import { GlobalStyles } from './styles/GlobalStyles';
import { theme } from './styles/theme';
import { Message, RecentSearch, AppState } from './types';
import { generateId, processMessage, getCitations } from './utils';

const App: React.FC = () => {
  // Initialize state from localStorage or use defaults
  const initialState: AppState = {
    messages: [],
    recentSearches: [],
    isSidebarCollapsed: window.innerWidth <= 992
  };
  
  // Load state from localStorage if available
  const loadState = (): AppState => {
    try {
      const savedState = localStorage.getItem('gradyNurseChatState');
      if (savedState) {
        const parsedState = JSON.parse(savedState);
        
        // Convert string dates back to Date objects
        if (parsedState.messages) {
          parsedState.messages = parsedState.messages.map((msg: any) => ({
            ...msg,
            timestamp: new Date(msg.timestamp)
          }));
        }
        
        if (parsedState.recentSearches) {
          parsedState.recentSearches = parsedState.recentSearches.map((search: any) => ({
            ...search,
            timestamp: new Date(search.timestamp)
          }));
        }
        
        // Always start with an empty messages array to show the welcome message
        return { 
          ...initialState, 
          ...parsedState,
          messages: [] // Force empty messages to show welcome message
        };
      }
    } catch (error) {
      console.error('Error loading state from localStorage:', error);
    }
    
    return initialState;
  };
  
  const [state, setState] = useState<AppState>(loadState);
  
  // Save state to localStorage whenever it changes
  useEffect(() => {
    try {
      localStorage.setItem('gradyNurseChatState', JSON.stringify(state));
    } catch (error) {
      console.error('Error saving state to localStorage:', error);
    }
  }, [state]);
  
  // Handle sending a message
  const handleSendMessage = (text: string) => {
    // Create user message
    const userMessage: Message = {
      id: generateId(),
      text,
      sender: 'user',
      timestamp: new Date()
    };
    
    // Add to messages
    setState(prevState => ({
      ...prevState,
      messages: [...prevState.messages, userMessage]
    }));
    
    // Add to recent searches
    const newSearch: RecentSearch = {
      id: generateId(),
      text,
      timestamp: new Date()
    };
    
    setState(prevState => {
      // Remove duplicate if exists
      const filteredSearches = prevState.recentSearches.filter(
        search => search.text.toLowerCase() !== text.toLowerCase()
      );
      
      // Add new search at the beginning
      const updatedSearches = [newSearch, ...filteredSearches].slice(0, 5);
      
      return {
        ...prevState,
        recentSearches: updatedSearches
      };
    });
    
    // Process message and generate response after a short delay
    setTimeout(() => {
      const responseText = processMessage(text);
      const citations = getCitations(text);
      
      const systemMessage: Message = {
        id: generateId(),
        text: responseText,
        sender: 'system',
        timestamp: new Date(),
        citations: citations.length > 0 ? citations : undefined
      };
      
      setState(prevState => ({
        ...prevState,
        messages: [...prevState.messages, systemMessage]
      }));
    }, 1000);
  };
  
  // Handle clearing the chat
  const handleClearChat = () => {
    setState(prevState => ({
      ...prevState,
      messages: []
    }));
  };
  
  // Handle toggling the sidebar
  const handleToggleSidebar = () => {
    setState(prevState => ({
      ...prevState,
      isSidebarCollapsed: !prevState.isSidebarCollapsed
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
      />
    </ThemeProvider>
  );
};

export default App;
