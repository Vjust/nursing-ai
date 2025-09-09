import React from "react";
import log from "loglevel";

log.info("Hints component mounted");

const Hints = () => {
  const prompts = [
    "What related policies and documents should be used in association with the fall prevention policy?",
    "What are the procedures for Pediatric IV?",
    "What is the policy statement for fall prevention at Grady?",
    "Can you explain the types of falls defined in the policy?",
    "What are the NDNQI® level of injury definitions?",
    "What procedures are in place for assessing fall risk?",
    "How is a fall prevention care plan implemented?",
    "What steps are taken in the post-fall process?",
  ];

  return (
    <div className="hints">
      <ul>
        {prompts.map((prompt, index) => (
          <li key={index}>{prompt}</li>
        ))}
      </ul>
    </div>
  );
};

export default Hints;
