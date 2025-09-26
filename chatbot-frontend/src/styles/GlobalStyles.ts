import { createGlobalStyle } from 'styled-components';
import { theme } from './theme';

export const GlobalStyles = createGlobalStyle`
  * {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
  }

  body {
    font-family: 'Segoe UI', 'Arial', sans-serif;
    line-height: 1.6;
    color: ${theme.colors.gradyDarkGray};
    background-color: #f0f2f5;
    height: 100vh;
    overflow: hidden;
  }

  button:focus, input:focus, a:focus {
    outline: 2px solid ${theme.colors.gradyBlue};
    outline-offset: 2px;
  }

  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(10px); }
    to { opacity: 1; transform: translateY(0); }
  }

  @keyframes bounce {
    0%, 60%, 100% { transform: translateY(0); }
    30% { transform: translateY(-5px); }
  }
`;
