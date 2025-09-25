import styled from 'styled-components';
import { theme } from '../../styles/theme';

export const AppWrapper = styled.div`
  display: flex;
  height: 100vh;
  width: 100vw;
  overflow: hidden;
`;

export const MainContent = styled.main`
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: margin-left ${theme.transitions.speed};
`;

export const MainHeader = styled.header`
  height: ${theme.sizes.headerHeight};
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  background-color: ${theme.colors.gradyWhite};
  border-bottom: 1px solid #e0e0e0;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
`;

export const HeaderLeft = styled.div`
  display: flex;
  align-items: center;
`;

export const MenuToggle = styled.button`
  background: none;
  border: none;
  color: ${theme.colors.gradyDarkGray};
  cursor: pointer;
  font-size: 1.2rem;
  margin-right: 15px;
  padding: 5px;
  border-radius: 50%;
  transition: background-color ${theme.transitions.speed};
  display: none;
  
  &:hover {
    background-color: ${theme.colors.gradyLightGray};
  }
  
  @media (max-width: ${theme.breakpoints.tablet}) {
    display: block;
  }
`;

export const HeaderTitle = styled.h1`
  font-size: 1.5rem;
  font-weight: 600;
  color: ${theme.colors.gradyBlack};
  
  @media (max-width: ${theme.breakpoints.mobile}) {
    font-size: 1.2rem;
  }
`;

export const HeaderRight = styled.div`
  display: flex;
  align-items: center;
`;

export const UserInfo = styled.div`
  display: flex;
  align-items: center;
`;

export const UserRole = styled.span`
  background-color: ${theme.colors.gradyRed};
  color: white;
  padding: 5px 10px;
  border-radius: 20px;
  font-size: 0.8rem;
  font-weight: 500;
`;
