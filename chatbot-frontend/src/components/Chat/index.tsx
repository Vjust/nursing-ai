import React, { useRef, useEffect } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faCommentMedical, faTrashAlt, faRobot } from '@fortawesome/free-solid-svg-icons';
import { ChatProps } from '../../types';
import Message from './Feedback';
import ChatInput from './ChatInput';
import SuggestionButton from './SuggestionButton';
import {
  ChatContainer,
  ChatHeader,
  ChatTitle,
  ChatActions,
  ChatMessages,
  WelcomeMessage,
  WelcomeIcon,
  WelcomeContent,
  WelcomeSuggestions
} from './styles';

const Chat: React.FC<ChatProps> = ({ messages, sendMessage, clearChat, loading }) => {
  const messagesEndRef = useRef<HTMLDivElement>(null);

  // Scroll to bottom when messages change
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleClearChat = () => {
    if (typeof clearChat === 'function') {
      clearChat();
      // Optionally clear localStorage here if not handled in parent
      localStorage.removeItem('messages');
      localStorage.removeItem('recentSearches');
    }
  };

  return (
    <ChatContainer>
      <ChatHeader>
        <ChatTitle>
          <FontAwesomeIcon icon={faCommentMedical} />
          <h2>Healthcare Policy Assistant</h2>
        </ChatTitle>
        {/* <ChatActions>
          <button onClick={handleClearChat} title="Clear chat history">
            <FontAwesomeIcon icon={faTrashAlt} />
          </button>
        </ChatActions> */}
      </ChatHeader>

      <ChatMessages>
        {messages.length === 0 ? (
          <WelcomeMessage>
            <WelcomeIcon>
              <FontAwesomeIcon icon={faRobot} />
            </WelcomeIcon>
            <WelcomeContent>
              <h3>Welcome to Grady Nurse Assistant</h3>
                <p>
                Please be specific with your question—include the situation, patient population, and setting.<br />
                (e.g., “What’s the IV flush frequency for a midline in acute care?”)<br />
                Refer to tip sheet under "Resources" for detailed instructions and guidance.
                </p>
                <p>Always refer to the full policy for complete guidance and to ensure compliance with all requirements.</p>
              <WelcomeSuggestions>
                <SuggestionButton
                  query="What are the infection control protocols?"
                  onClick={sendMessage}
                >
                  Infection Control Protocols
                </SuggestionButton>
                <SuggestionButton
                  query="How do I document medication administration?"
                  onClick={sendMessage}
                >
                  Medication Documentation
                </SuggestionButton>
                <SuggestionButton
                  query="What are the fall prevention guidelines?"
                  onClick={sendMessage}
                >
                  Fall Prevention
                </SuggestionButton>
              </WelcomeSuggestions>
            </WelcomeContent>
          </WelcomeMessage>
        ) : (
          messages.map(message => (
            <Message key={message.id} message={message} />
          ))
        )}
        <div ref={messagesEndRef} />
      </ChatMessages>

      <ChatInput onSendMessage={sendMessage} loading={loading} />
    </ChatContainer>
  );
};

export default Chat;
