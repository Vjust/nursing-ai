import React, { useState } from 'react';
import ReactMarkdown from 'react-markdown';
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
  CitationLink,
  MarkdownBlock,
  QuestionBlock
} from './styles';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';

const API_HOST =
  window.location.hostname === 'localhost'
    ? 'http://localhost:8000'
    : window.location.origin;

const Message: React.FC<MessageProps> = ({ message }) => {
  const isUser = message.sender === 'user';
  const [feedback, setFeedback] = useState<'like' | 'dislike' | null>(null);

  const handleFeedback = async (type: 'like' | 'dislike') => {
    setFeedback(prev => prev === type ? null : type);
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
          {isUser ? (
            <QuestionBlock>
              {message.text}
            </QuestionBlock>
          ) : (
            <MarkdownBlock>
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                rehypePlugins={[rehypeRaw]}
              >
                {message.text}
              </ReactMarkdown>
            </MarkdownBlock>
          )}
        </MessageText>
        {!isUser && message.citations && message.citations.length > 0 && (
          <CitationLinks>
            <strong>Sources: </strong>
            <ol>
              {Array.from(
                new Map(
                  message.citations.map(citation => [
                    citation.url || citation.filename || citation.document_id,
                    citation
                  ])
                ).values()
              ).map((citation, index) => (
                <li key={citation.document_id || index}>
                  {citation.filename ? citation.filename.split('/').pop() : citation.document_id}
                </li>
              ))}
            </ol>
          </CitationLinks>
        )}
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
