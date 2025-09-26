import React from 'react';
import { SuggestionButtonProps } from '../../types';
import { SuggestionButton as StyledSuggestionButton } from './styles';

const SuggestionButton: React.FC<SuggestionButtonProps> = ({ query, onClick, children }) => {
  return (
    <StyledSuggestionButton onClick={() => onClick(query)}>
      {children}
    </StyledSuggestionButton>
  );
};

export default SuggestionButton;
