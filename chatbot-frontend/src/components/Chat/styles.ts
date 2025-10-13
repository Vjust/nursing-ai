import styled from 'styled-components';
import { theme } from '../../styles/theme';

export const ChatContainer = styled.div`
  flex: 1;
  display: flex;
  flex-direction: column;
  background-color: ${theme.colors.gradyWhite};
  overflow: hidden;
`;

export const ChatHeader = styled.div`
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  background-color: ${theme.colors.gradyLightGray};
  border-bottom: 1px solid #e0e0e0;
`;

export const ChatTitle = styled.div`
  display: flex;
  align-items: center;
  gap: 10px;
  color: ${theme.colors.gradyRed};

  h2 {
    font-size: 1.2rem;
    font-weight: 600;
  }

  svg {
    font-size: 1.2rem;
  }
`;

export const ChatActions = styled.div`
  button {
    background: none;
    border: none;
    color: ${theme.colors.gradyDarkGray};
    cursor: pointer;
    font-size: 1rem;
    padding: 5px 10px;
    border-radius: 5px;
    transition: background-color ${theme.transitions.speed};

    &:hover {
      background-color: ${theme.colors.gradyLightBlue};
    }
  }
`;

export const ChatMessages = styled.div`
  flex: 1;
  padding: 20px;
  overflow-y: auto;
  background-color: #f9f9f9;
  display: flex;
  flex-direction: column;
  gap: 20px;

  @media (max-width: ${theme.breakpoints.mobile}) {
    padding: 15px;
  }
`;

export const WelcomeMessage = styled.div`
  display: flex;
  gap: 15px;
  background-color: ${theme.colors.gradyWhite};
  border-radius: 10px;
  padding: 20px;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.05);
  animation: fadeIn 0.5s ease-out;

  @media (max-width: ${theme.breakpoints.mobile}) {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }
`;

export const WelcomeIcon = styled.div`
  width: 50px;
  height: 50px;
  background-color: ${theme.colors.gradyRed};
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
`;

export const WelcomeContent = styled.div`
  h3 {
    color: ${theme.colors.gradyRed};
    margin-bottom: 10px;
    font-size: 1.2rem;
  }
`;

export const WelcomeSuggestions = styled.div`
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 15px;

  @media (max-width: ${theme.breakpoints.mobile}) {
    justify-content: center;
  }
`;

export const SuggestionButton = styled.button`
  background-color: ${theme.colors.gradyLightBlue};
  border: 1px solid ${theme.colors.gradyBlue};
  color: ${theme.colors.gradyDarkBlue};
  padding: 8px 15px;
  border-radius: 20px;
  cursor: pointer;
  transition: all ${theme.transitions.speed};
  font-size: 0.9rem;

  &:hover {
    background-color: ${theme.colors.gradyBlue};
    color: white;
  }
`;

export const MessageWrapper = styled.div<{ $isUser: boolean }>`
  display: flex;
  gap: 15px;
  max-width: 80%;
  animation: fadeIn 0.3s ease-out;
  align-self: ${props => props.$isUser ? 'flex-end' : 'flex-start'};
  flex-direction: ${props => props.$isUser ? 'row-reverse' : 'row'};

  @media (max-width: ${theme.breakpoints.mobile}) {
    max-width: 90%;
  }
`;

export const MessageAvatar = styled.div<{ $isUser: boolean }>`
  width: 40px;
  height: 40px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.2rem;
  flex-shrink: 0;
  background-color: ${props => props.$isUser ? theme.colors.gradyBlue : theme.colors.gradyLightBlue};
  color: ${props => props.$isUser ? 'white' : theme.colors.gradyBlue};
`;

export const MessageBubble = styled.div<{ $isUser: boolean }>`
  padding: 15px;
  border-radius: 18px;
  position: relative;
  background-color: ${props => props.$isUser ? theme.colors.gradyBlue : theme.colors.gradyWhite};
  color: ${props => props.$isUser ? 'white' : 'inherit'};
  border-top-${props => props.$isUser ? 'right' : 'left'}-radius: 4px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);
`;

export const MessageInfo = styled.div`
  display: flex;
  justify-content: space-between;
  margin-bottom: 5px;
  font-size: 0.8rem;
  flex-wrap: wrap;
  gap: 5px;
`;

export const MessageSender = styled.span`
  font-weight: 600;
`;

export const MessageTime = styled.span<{ $isUser: boolean }>`
  color: ${props => props.$isUser ? 'rgba(255, 255, 255, 0.8)' : '#888'};
  font-size: 0.75rem;
  white-space: nowrap;
`;

export const MessageText = styled.div`
  p {
    margin-bottom: 10px;

    &:last-child {
      margin-bottom: 0;
    }
  }
`;

export const CitationLinks = styled.div`
  margin-top: 8px;
  padding: 8px 12px;
  background: #f6f8fa;
  border-radius: 6px;
  font-size: 0.95em;
  color: #333;

  ol {
    padding-left: 20px;
    margin: 0;
    list-style-type: decimal;
  }

  li {
    margin-bottom: 2px;
  }
`;

export const CitationLink = styled.a`
  color: #0077cc;
  text-decoration: underline;
  margin-right: 8px;
  word-break: break-all;

  &:hover {
    color: #0055a5;
    // text-decoration: underline;
    text-decoration: none;
  }
`;

export const MessageFeedback = styled.div`
  display: flex;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 5px;
`;

export const FeedbackButton = styled.button<{ $active?: boolean }>`
  background: none;
  border: none;
  color: ${props => props.$active ? theme.colors.gradyBlue : '#aaa'};
  cursor: pointer;
  padding: 2px 5px;
  font-size: 0.9rem;
  transition: color 0.2s, transform 0.2s;

  &:hover {
    color: ${props => props.$active ? theme.colors.gradyBlue : theme.colors.gradyDarkGray};
    transform: scale(1.1);
  }
`;

export const TypingIndicator = styled.div`
  display: flex;
  padding: 15px;
  background-color: ${theme.colors.gradyWhite};
  border-radius: 18px;
  border-top-left-radius: 4px;
  max-width: 100px;
  align-self: flex-start;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.1);

  span {
    height: 8px;
    width: 8px;
    background-color: ${theme.colors.gradyDarkGray};
    border-radius: 50%;
    display: inline-block;
    margin-right: 5px;
    animation: bounce 1.3s linear infinite;

    &:nth-child(2) {
      animation-delay: 0.15s;
    }

    &:nth-child(3) {
      animation-delay: 0.3s;
      margin-right: 0;
    }
  }
`;

export const ChatInputContainer = styled.div`
  padding: 15px 20px;
  background-color: ${theme.colors.gradyWhite};
  border-top: 1px solid #e0e0e0;
`;

export const InputWrapper = styled.div`
  display: flex;
  position: relative;
`;

export const ChatInput = styled.input`
  flex: 1;
  padding: 12px 15px;
  border: 1px solid #ddd;
  border-radius: 25px;
  font-size: 1rem;
  outline: none;
  transition: border-color ${theme.transitions.speed};

  &:focus {
    border-color: ${theme.colors.gradyRed};
    box-shadow: 0 0 0 2px rgba(228, 30, 38, 0.2);
  }
`;

export const SendButton = styled.button`
  background-color: ${theme.colors.gradyRed};
  color: white;
  border: none;
  border-radius: 50%;
  width: 44px;
  height: 44px;
  margin-left: 10px;
  cursor: pointer;
  transition: background-color ${theme.transitions.speed};
  display: flex;
  align-items: center;
  justify-content: center;

  &:hover {
    background-color: ${theme.colors.gradyDarkRed};
  }

  svg {
    font-size: 1.2rem;
  }
`;

export const InputFooter = styled.div`
  margin-top: 10px;
  text-align: center;
  font-size: 0.8rem;
  color: #888;
`;

export const SkeletonLoader = styled.div`
  width: 80%;
  height: 32px;
  margin: 12px auto;
  border-radius: 8px;
  background: linear-gradient(90deg, #eee 25%, #ddd 50%, #eee 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.2s infinite linear;

  @keyframes skeleton-loading {
    0% {
      background-position: 200% 0;
    }
    100% {
      background-position: -200% 0;
    }
  }
`;

export const MarkdownBlock = styled.div`
  padding: 8px 12px;
  background: #fff;
  border-radius: 6px;
  margin-bottom: 8px;
  font-size: 1em;
  color: #222;
  box-shadow: 0 1px 2px rgba(0,0,0,0.03);

  ul, ol {
    margin-left: 24px;
    margin-bottom: 10px;
    padding-left: 18px;
  }

  li {
    margin-bottom: 4px;
    line-height: 1.5;
    list-style-position: inside;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0;
    background: #f6f8fa;
    border-radius: 4px;
    font-size: 0.97em;
    box-shadow: 0 1px 2px rgba(0,0,0,0.03);
  }

  th, td {
    text-align: left;
    padding: 6px 10px;
    border-bottom: 1px solid #eee;
  }

  th {
    background: #f0f4f8;
    font-weight: 600;
    border-bottom: 1px solid #ddd;
  }

  tr:last-child td {
    border-bottom: none;
  }
`;

export const QuestionBlock = styled.div`
  padding: 8px 12px;
  border-radius: 6px;
  margin-bottom: 8px;
  font-size: 1em;
  box-shadow: 0 1px 2px rgba(0,0,0,0.03);
`;
