import { Citation } from '../types';

/**
 * Generates a unique ID for messages and searches
 */
export const generateId = (): string => {
  return Math.random().toString(36).substring(2, 15) + Math.random().toString(36).substring(2, 15);
};

/**
 * Formats a date to a string in the format "MMM D, YYYY, hh:mm AM/PM"
 */
export const formatDate = (date: Date): string => {
  return date.toLocaleDateString([], { month: 'short', day: 'numeric', year: 'numeric' }) +
    ', ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
};

/**
 * Mock citations for the chatbot responses
 */
export const mockCitations: { [key: string]: Citation[] } = {
  "patient care": [
    { document_id: generateId(), filename: "Grady Hospital Patient Care Manual", url: "#patient-care-manual" },
    { document_id: generateId(), filename: "ANA Standards of Practice", url: "#ana-standards" }
  ],
  "medication": [
    { document_id: generateId(), filename: "Grady Medication Administration Policy", url: "#medication-policy" },
    { document_id: generateId(), filename: "Joint Commission Medication Safety", url: "#jc-med-safety" }
  ],
  "emergency": [
    { document_id: generateId(), filename: "Grady Emergency Response Protocol", url: "#emergency-protocol" },
    { document_id: generateId(), filename: "Hospital Emergency Preparedness Guide", url: "#emergency-guide" }
  ],
  "infection": [
    { document_id: generateId(), filename: "CDC Infection Control Guidelines", url: "#cdc-guidelines" },
    { document_id: generateId(), filename: "Grady Infection Prevention Manual", url: "#infection-manual" }
  ],
  "documentation": [
    { document_id: generateId(), filename: "Grady Documentation Standards", url: "#documentation-standards" },
    { document_id: generateId(), filename: "Nursing Documentation Best Practices", url: "#documentation-practices" }
  ],
  "vital signs": [
    { document_id: generateId(), filename: "Vital Signs Assessment Protocol", url: "#vital-signs-protocol" },
    { document_id: generateId(), filename: "ANA Measurement Standards", url: "#measurement-standards" }
  ],
  "fall prevention": [
    { document_id: generateId(), filename: "Grady Fall Prevention Protocol", url: "#fall-prevention" },
    { document_id: generateId(), filename: "Patient Safety Guidelines", url: "#patient-safety" }
  ],
  "pain management": [
    { document_id: generateId(), filename: "Pain Assessment and Management", url: "#pain-management" },
    { document_id: generateId(), filename: "WHO Pain Management Ladder", url: "#who-pain-ladder" }
  ],
  "wound care": [
    { document_id: generateId(), filename: "Wound Care Best Practices", url: "#wound-care" },
    { document_id: generateId(), filename: "Wound Assessment Guidelines", url: "#wound-assessment" }
  ]
};

/**
 * Knowledge base for the chatbot
 */
export const knowledgeBase: { [key: string]: string } = {
  "patient care protocols": "Standard patient care protocols include regular vital sign monitoring, medication administration according to prescribed schedules, and documentation of all care activities. Always follow universal precautions and maintain patient dignity.",
  "medication guidelines": "All medications must be verified using the five rights: right patient, right medication, right dose, right route, and right time. Double-check high-alert medications with another nurse before administration.",
  "emergency procedures": "In case of emergency, follow the RACE protocol: Rescue patients in immediate danger, Activate the alarm, Contain the emergency, Extinguish/Evacuate as appropriate. Code Blue indicates cardiac arrest, Code Red indicates fire.",
  "infection control": "Standard precautions include hand hygiene before and after patient contact, proper PPE usage, and safe disposal of sharps. Contact isolation requires gown and gloves, droplet isolation adds a mask, and airborne isolation requires an N95 respirator.",
  "documentation requirements": "All patient care must be documented in the electronic health record (EHR) in a timely manner. Documentation should be objective, accurate, and include patient responses to interventions. Use approved abbreviations only.",
  "vital signs": "Standard vital signs include temperature, pulse, respiration, blood pressure, and pain level. Adult normal ranges: Temperature 97.8-99.1°F, Pulse 60-100 bpm, Respiration 12-20 breaths/min, BP <120/80 mmHg.",
  "fall prevention": "Assess fall risk using the Morse Fall Scale. Interventions include bed alarms, hourly rounding, non-slip footwear, and keeping personal items within reach. Document all interventions and reassess risk regularly.",
  "pain management": "Assess pain using appropriate scale (numeric 0-10 for adults, FACES for children). Document location, quality, and intensity. Use both pharmacological and non-pharmacological interventions as appropriate.",
  "wound care": "Assess wounds for size, depth, drainage, odor, and surrounding tissue. Clean wounds according to protocol, apply appropriate dressings, and document appearance. Report signs of infection immediately.",
  "medication administration": "Follow the five rights of medication administration: right patient, right drug, right dose, right route, and right time. Document all medications immediately after administration and monitor for adverse effects.",
  "fall prevention guidelines": "Implement fall prevention measures including bed alarms, non-slip footwear, adequate lighting, clear pathways, and regular toileting schedules. Assess fall risk on admission and with any change in condition."
};

/**
 * Get citations for a message based on keywords
 */
export const getCitations = (message: string): Citation[] => {
  const lowerMessage = message.toLowerCase();
  let citations: Citation[] = [];

  // Check for keywords in the message and add relevant citations
  for (const keyword in mockCitations) {
    if (lowerMessage.includes(keyword)) {
      citations = [...citations, ...mockCitations[keyword]];
    }
  }

  // Return unique citations (no duplicates)
  return Array.from(new Map(citations.map(item => [item.document_id, item])).values());
};

/**
 * Process a message and generate a response
 */
export const processMessage = (message: string): string => {
  // Convert message to lowercase for easier matching
  const lowerMessage = message.toLowerCase();

  // Check if the message matches any keywords in our knowledge base
  for (const keyword in knowledgeBase) {
    if (lowerMessage.includes(keyword)) {
      return knowledgeBase[keyword];
    }
  }

  // Default responses if no match is found
  const defaultResponses = [
    "I don't have specific information on that topic. Would you like me to search for policy documents related to this query?",
    "That's not in my immediate knowledge base. I can escalate this question to the policy team if you'd like.",
    "I don't have that information readily available. Would you like me to check with the clinical education department?",
    "I'm not finding that in our current policy database. Would you like me to notify the policy administrator about this gap?"
  ];

  return defaultResponses[Math.floor(Math.random() * defaultResponses.length)];
};
