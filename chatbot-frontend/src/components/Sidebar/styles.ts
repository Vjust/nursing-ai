import styled from 'styled-components';
import { theme } from '../../styles/theme';

export const SidebarContainer = styled.aside<{ $isCollapsed: boolean }>`
  width: ${props => props.$isCollapsed ? '0' : theme.sizes.sidebarWidth};
  height: 100%;
  background-color: ${theme.colors.gradyWhite};
  border-right: 1px solid #e0e0e0;
  display: flex;
  flex-direction: column;
  transition: width ${theme.transitions.speed};
  overflow: hidden;
  box-shadow: 2px 0 5px rgba(0, 0, 0, 0.05);
  z-index: 100;
  padding: ${props => props.$isCollapsed ? '0' : 'inherit'};

  @media (max-width: ${theme.breakpoints.tablet}) {
    position: fixed;
    left: 0;
    top: 0;
    transform: ${props => props.$isCollapsed ? 'translateX(-100%)' : 'translateX(0)'};
    z-index: 1000;
  }
`;

export const SidebarHeader = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 15px;
  border-bottom: 1px solid #e0e0e0;
  height: ${theme.sizes.headerHeight};
`;

export const SidebarToggle = styled.button<{ $isCollapsed: boolean }>`
  background: none;
  border: none;
  color: ${theme.colors.gradyDarkGray};
  cursor: pointer;
  font-size: 1.2rem;
  padding: 5px;
  border-radius: 50%;
  transition: background-color ${theme.transitions.speed};
  position: relative;
  z-index: 1001;
  aria-label: "Toggle sidebar";

  &:hover {
    background-color: ${theme.colors.gradyLightGray};
  }

  ${props => props.$isCollapsed && `
    position: fixed;
    left: 10px;
    top: 15px;
    background-color: ${theme.colors.gradyLightGray};
    box-shadow: 0 2px 5px rgba(0, 0, 0, 0.1);
  `}

  i {
    transform: ${props => props.$isCollapsed ? 'rotate(180deg)' : 'none'};
  }
`;

export const SidebarNav = styled.nav`
  flex: 1;
  overflow-y: auto;
  padding: 15px 0;
`;

export const NavSection = styled.div`
  margin-bottom: 20px;
  padding: 0 15px;
`;

export const NavSectionTitle = styled.h3`
  color: ${theme.colors.gradyRed};
  font-size: 0.9rem;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 10px;
  padding-bottom: 5px;
  border-bottom: 1px solid #e0e0e0;
`;

export const NavList = styled.ul`
  list-style: none;
`;

export const NavItem = styled.li`
  margin-bottom: 5px;
`;

export const NavLink = styled.a`
  display: flex;
  align-items: center;
  padding: 10px;
  color: ${theme.colors.gradyDarkGray};
  text-decoration: none;
  border-radius: 5px;
  transition: background-color ${theme.transitions.speed};
  cursor: pointer;

  &:hover {
    background-color: ${theme.colors.gradyLightBlue};
  }

  i {
    margin-right: 10px;
    width: 20px;
    text-align: center;
    color: ${theme.colors.gradyRed};
  }
`;

export const EmptyItem = styled.li`
  padding: 10px;
  color: #999;
  font-style: italic;
`;

export const SidebarFooter = styled.div`
  padding: 15px;
  text-align: center;
  font-size: 0.8rem;
  color: #888;
  border-top: 1px solid #e0e0e0;
`;
