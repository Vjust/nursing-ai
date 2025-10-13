import React from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import {
  faChevronLeft,
  faProcedures,
  faPills,
  faExclamationTriangle,
  faVirus,
  faClipboardList,
  faBookMedical,
  faNotesMedical,
  faQuestionCircle,
  faTrashAlt
} from '@fortawesome/free-solid-svg-icons';
import { SidebarProps, RecentSearch } from '../../types';
import {
  SidebarContainer,
  SidebarHeader,
  SidebarToggle,
  SidebarNav,
  NavSection,
  NavSectionTitle,
  NavList,
  NavItem,
  NavLink,
  EmptyItem,
  SidebarFooter
} from './styles';

const Sidebar: React.FC<SidebarProps> = ({
  isCollapsed,
  toggleSidebar,
  recentSearches,
  handleQuickLinkClick,
  handleRecentSearchClick,
  clearChat
}) => {
  return (
    <SidebarContainer $isCollapsed={isCollapsed}>
      <SidebarHeader>
        {/* Inline SVG logo */}
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 50" width="120">
          {/* Red Cross Symbol */}
          <rect x="5" y="15" width="30" height="10" fill="#E41E26" />
          <rect x="15" y="5" width="10" height="30" fill="#E41E26" />

          {/* Grady Text */}
          <text x="45" y="30" fontFamily="Arial, sans-serif" fontSize="24" fontWeight="bold" fill="#000000">Grady</text>
        </svg>
        <SidebarToggle $isCollapsed={isCollapsed} onClick={toggleSidebar} aria-label="Toggle sidebar">
          <FontAwesomeIcon icon={faChevronLeft} />
        </SidebarToggle>
      </SidebarHeader>

      <SidebarNav>
        <NavSection>
          <NavSectionTitle>Quick Access</NavSectionTitle>
          <NavList>
            <NavItem>
              <NavLink onClick={() => handleQuickLinkClick("Patient Care Protocols")}>
                <FontAwesomeIcon icon={faProcedures} /> Patient Care
              </NavLink>
            </NavItem>
            <NavItem>
              <NavLink onClick={() => handleQuickLinkClick("Medication Guidelines")}>
                <FontAwesomeIcon icon={faPills} /> Medication
              </NavLink>
            </NavItem>
            <NavItem>
              <NavLink onClick={() => handleQuickLinkClick("Emergency Procedures")}>
                <FontAwesomeIcon icon={faExclamationTriangle} /> Emergency
              </NavLink>
            </NavItem>
            <NavItem>
              <NavLink onClick={() => handleQuickLinkClick("Infection Control")}>
                <FontAwesomeIcon icon={faVirus} /> Infection Control
              </NavLink>
            </NavItem>
            <NavItem>
              <NavLink onClick={() => handleQuickLinkClick("Documentation Requirements")}>
                <FontAwesomeIcon icon={faClipboardList} /> Documentation
              </NavLink>
            </NavItem>
          </NavList>
        </NavSection>

        <NavSection>
          <NavSectionTitle style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            Recent Searches
            <button
              onClick={clearChat}
              title="Clear recent searches"
              style={{ background: 'none', border: 'none', cursor: 'pointer', padding: 0, marginLeft: 8 }}
            >
              <FontAwesomeIcon icon={faTrashAlt} />
            </button>
          </NavSectionTitle>
          <NavList>
            {recentSearches.length === 0 ? (
              <EmptyItem>No recent searches</EmptyItem>
            ) : (
              recentSearches.map((search: RecentSearch) => (
                <NavItem key={search.id}>
                  <NavLink onClick={() => handleRecentSearchClick(search.text)}>
                    {search.text}
                  </NavLink>
                </NavItem>
              ))
            )}
          </NavList>
        </NavSection>

        <NavSection>
          <NavSectionTitle>Resources</NavSectionTitle>
          <NavList>
            <NavItem>
              <NavLink href="#">
                <FontAwesomeIcon icon={faBookMedical} /> Tip Sheet<br />(under Construction)
              </NavLink>
            </NavItem>
            <NavItem>
              <NavLink href="#">
                <FontAwesomeIcon icon={faNotesMedical} /> Clinical Guidelines
              </NavLink>
            </NavItem>
            <NavItem>
              <NavLink href="#">
                <FontAwesomeIcon icon={faQuestionCircle} /> Help Center
              </NavLink>
            </NavItem>
          </NavList>
        </NavSection>
      </SidebarNav>

      <SidebarFooter>
        <p>&copy; 2025 Grady Health</p>
      </SidebarFooter>
    </SidebarContainer>
  );
};

export default Sidebar;
