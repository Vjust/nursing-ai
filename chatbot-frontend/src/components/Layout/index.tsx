import React, { useState, useEffect } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faBars } from '@fortawesome/free-solid-svg-icons';
import Sidebar from '../Sidebar';
import Chat from '../Chat';
import { Message, RecentSearch } from '../../types';
import {
  AppWrapper,
  MainContent,
  MainHeader,
  HeaderLeft,
  MenuToggle,
  HeaderTitle,
  HeaderRight,
  UserRole
} from './styles';

interface LayoutProps {
  messages: Message[];
  recentSearches: RecentSearch[];
  isSidebarCollapsed: boolean;
  sendMessage: (message: string) => void;
  clearChat: () => void;
  toggleSidebar: () => void;
  handleQuickLinkClick: (query: string) => void;
  handleRecentSearchClick: (search: string) => void;
  loading: boolean;
}

const Layout: React.FC<LayoutProps> = ({
  messages,
  recentSearches,
  isSidebarCollapsed,
  sendMessage,
  clearChat,
  toggleSidebar,
  handleQuickLinkClick,
  handleRecentSearchClick,
  loading
}) => {
  const [isMobile, setIsMobile] = useState(window.innerWidth <= 992);

  // Handle window resize
  useEffect(() => {
    const handleResize = () => {
      setIsMobile(window.innerWidth <= 992);
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  return (
    <AppWrapper>
      <Sidebar
        isCollapsed={isSidebarCollapsed}
        toggleSidebar={toggleSidebar}
        recentSearches={recentSearches}
        handleQuickLinkClick={handleQuickLinkClick}
        handleRecentSearchClick={handleRecentSearchClick}
        clearChat={clearChat}
      />

      <MainContent>
        <MainHeader>
          <HeaderLeft>
            {isMobile && (
              <MenuToggle onClick={toggleSidebar}>
                <FontAwesomeIcon icon={faBars} />
              </MenuToggle>
            )}
            <HeaderTitle>Nurse Policy & Care Assistant</HeaderTitle>
          </HeaderLeft>

          <HeaderRight>
            <UserRole>Nurse Portal</UserRole>
          </HeaderRight>
        </MainHeader>

        <Chat
          messages={messages}
          sendMessage={sendMessage}
          clearChat={clearChat}
          loading={loading}
        />
      </MainContent>
    </AppWrapper>
  );
};

export default Layout;
