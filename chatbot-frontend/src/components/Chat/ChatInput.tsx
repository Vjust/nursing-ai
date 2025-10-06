import React, { useState } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faPaperPlane } from '@fortawesome/free-solid-svg-icons';
import { ChatInputProps } from '../../types';
import {
  ChatInputContainer,
  InputWrapper,
  ChatInput as StyledChatInput,
  SendButton,
  InputFooter,
  SkeletonLoader,
} from './styles';

interface Props extends ChatInputProps {
  loading?: boolean;
}

const ChatInput: React.FC<Props> = ({ onSendMessage, loading }) => {
  const [message, setMessage] = useState('');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (message.trim() === '' || loading) return;

    onSendMessage(message);
    setMessage('');
  };

  return (
    <ChatInputContainer>
      <form onSubmit={handleSubmit}>
        {loading && (
          <>
            <SkeletonLoader />
          </>
        )}
        <InputWrapper>
          <StyledChatInput
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Type your question about policies or procedures..."
            disabled={loading}
          />
          <SendButton type="submit" title="Send message" disabled={loading}>
            <FontAwesomeIcon icon={faPaperPlane} />
          </SendButton>
        </InputWrapper>

      </form>
      <InputFooter>
        <p>All information is confidential and for healthcare professional use only.</p>
      </InputFooter>
    </ChatInputContainer>
  );
};

export default ChatInput;
