import React, { useState } from 'react';
import { FontAwesomeIcon } from '@fortawesome/react-fontawesome';
import { faUser, faRobot, faThumbsUp, faThumbsDown } from '@fortawesome/free-solid-svg-icons';
import { MessageProps } from '../../types';
import { formatDate } from '../../utils';
import {
  MessageWrapper,
  MessageAvatar,
  MessageBubble,
  MessageInfo,
  MessageSender,
  MessageTime,
  MessageText,
  MessageFeedback,
  FeedbackButton,
  CitationLinks,
  CitationLink
} from './styles';

const API_HOST =
  window.location.hostname === 'localhost'
    ? 'http://localhost:8000' // local backend
    : window.location.origin; // develoment, production backend

const Message: React.FC<MessageProps> = ({ message }) => {
  const isUser = message.sender === 'user';
  const [feedback, setFeedback] = useState<'like' | 'dislike' | null>(null);

  const handleFeedback = async (type: 'like' | 'dislike') => {
    setFeedback(prev => prev === type ? null : type);
    // Send feedback to FastAPI backend
    try {
      await fetch(`${API_HOST}/api/feedback`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          conversation_id: message.conversation_id ?? message.id,
          user_id: message.sender ?? 'default_user',
          feedback: type === 'like' ? 1 : -1
        })
      });
    } catch (err) {
      // Optionally show error to user
      console.error('Failed to send feedback:', err);
    }
  };

  return (
    <MessageWrapper $isUser={isUser}>
      <MessageAvatar $isUser={isUser}>
        <FontAwesomeIcon icon={isUser ? faUser : faRobot} />
      </MessageAvatar>
      <MessageBubble $isUser={isUser}>
        <MessageInfo>
          <MessageSender>{isUser ? message.sender : 'Grady Assistant'}</MessageSender>
          <MessageTime $isUser={isUser}>{formatDate(message.timestamp)}</MessageTime>
        </MessageInfo>
        <MessageText>
          <p>{message.text}</p>
          {!isUser && message.citations && message.citations.length > 0 && (
            <CitationLinks>
              <strong>Sources: </strong>
              {message.citations.map((citation, index) => (
                <CitationLink
                  key={citation.document_id}
                  href={citation.url}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  [{index + 1}] {citation.filename}
                </CitationLink>
              ))}
            </CitationLinks>
          )}
        </MessageText>
        {!isUser && (
          <MessageFeedback>
            <FeedbackButton
              $active={feedback === 'like'}
              onClick={() => handleFeedback('like')}
              title="This was helpful"
            >
              <FontAwesomeIcon icon={faThumbsUp} />
            </FeedbackButton>
            <FeedbackButton
              $active={feedback === 'dislike'}
              onClick={() => handleFeedback('dislike')}
              title="This was not helpful"
            >
              <FontAwesomeIcon icon={faThumbsDown} />
            </FeedbackButton>
          </MessageFeedback>
        )}
      </MessageBubble>
    </MessageWrapper>
  );
};

export default Message;
