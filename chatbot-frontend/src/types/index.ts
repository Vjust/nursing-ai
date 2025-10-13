export interface Message {
  id: string;
  conversation_id?: string;
  text: string;
  sender: 'user' | 'system';
  timestamp: Date;
  citations?: Citation[];
}

export interface Citation {
  document_id: string;
  filename: string;
  url: string;
}

export interface KnowledgeBase {
  [key: string]: string;
}

export interface RecentSearch {
  id: string;
  text: string;
  timestamp: Date;
}

export interface SidebarProps {
  isCollapsed: boolean;
  toggleSidebar: () => void;
  recentSearches: RecentSearch[];
  handleQuickLinkClick: (query: string) => void;
  handleRecentSearchClick: (search: string) => void;
  clearChat: () => void;
}

export interface ChatProps {
  messages: Message[];
  sendMessage: (message: string) => void;
  clearChat: () => void;
  loading: boolean;
}

export interface MessageProps {
  message: Message;
}

export interface ChatInputProps {
  onSendMessage: (message: string) => void;
}

export interface SuggestionButtonProps {
  query: string;
  onClick: (query: string) => void;
  children: React.ReactNode;
}

export interface AppState {
  messages: Message[];
  recentSearches: RecentSearch[];
  isSidebarCollapsed: boolean;
}
