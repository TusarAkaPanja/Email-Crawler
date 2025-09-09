"""
OpenAI services for CliniDent application.

This module provides services for integrating with OpenAI's GPT-4o-mini model
to analyze dental consultation transcriptions and extract relevant information
for template filling.
"""

import json
import logging
import asyncio
from typing import Dict, List, Any, Optional
from django.conf import settings
import openai

logger = logging.getLogger(__name__)


import asyncio
import logging
from typing import Dict, Any
from django.conf import settings
from openai import OpenAI

logger = logging.getLogger(__name__)

class OpenAIService:
    """
    Service class for OpenAI GPT-4o-mini integration.

    This service handles the communication with OpenAI's API to analyze
    dental consultation transcriptions and extract relevant information
    for template form filling.
    """

    def __init__(self):
        """Initialize the OpenAI service with API key from settings."""
        self.api_key = getattr(settings, 'OPENAI_API_KEY', None)
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not found in Django settings")

        self.client = OpenAI(api_key=self.api_key)

        # Model configuration
        self.model = "gpt-4o-mini"
        self.max_tokens = 2000
        self.temperature = 0.3  # Lower temperature for more consistent medical responses

    async def analyze_transcription_for_template(
        self,
        transcription: str,
        template_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze transcription and extract relevant information for template filling.
        """
        try:
            # Create the prompt for AI analysis
            prompt = self._create_dental_analysis_prompt(transcription, template_data)

            # Call OpenAI API
            response_text = await self._call_openai_api(prompt)

            # Parse and structure the response
            guessed_answers = self._parse_ai_response(response_text, template_data)

            return {
                'template_uuid': template_data.get('uuid'),
                'sections': guessed_answers,
                'confidence': self._calculate_confidence(response_text)
            }

        except Exception as e:
            logger.error(f"Error analyzing transcription: {str(e)}")
            return {
                'template_uuid': template_data.get('uuid'),
                'sections': [],
                'confidence': 0.0,
                'error': str(e)
            }

    async def _call_openai_api(self, prompt: str) -> str:
        """
        Make an asynchronous call to OpenAI API using run_in_executor
        (since SDK is sync-only).
        """
        try:
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are an expert dental assistant AI specialized in analyzing "
                                "patient consultations and extracting relevant medical information "
                                "for form completion."
                            )
                        },
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    top_p=0.9,
                    frequency_penalty=0.0,
                    presence_penalty=0.0,
                )
            )
            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"OpenAI API call failed: {str(e)}")
            raise

    def _create_dental_analysis_prompt(self, transcription: str, template_data: Dict[str, Any]) -> str:
        """
        Create a comprehensive prompt for dental consultation analysis.
        """
        template_name = template_data.get('name', 'Dental Consultation')
        sections_info = []

        for section in template_data.get('sections', []):
            section_name = section.get('name', 'Section')
            section_uuid = section.get('uuid', '')
            lines_info = []

            for line in section.get('lines', []):
                line_label = line.get('label', '')
                line_uuid = line.get('uuid', '')
                action_items = line.get('action_items', [])

                line_info = f"  - {line_label} (UUID: {line_uuid}): "
                for item in action_items:
                    action_type = item.get('action_type', 'text')
                    action_uuid = item.get('uuid', '')
                    options = item.get('action_options', [])
                    placeholder = item.get('action_placeholder_text', '')

                    if action_type == 'select' and options:
                        line_info += f"Select from {options} (UUID: {action_uuid}) "
                    elif action_type == 'number':
                        line_info += f"Numeric value (UUID: {action_uuid}) "
                    elif action_type == 'custom':
                        component = item.get('action_component', '')
                        if component == 'teeth_chart':
                            line_info += f"Tooth number (1-32) (UUID: {action_uuid}) "
                        elif component == 'anesthesia_list':
                            line_info += f"Anesthesia type (UUID: {action_uuid}) "
                    else:
                        line_info += f"Text value (UUID: {action_uuid}) "

                    if placeholder:
                        line_info += f"({placeholder}) "

                lines_info.append(line_info.strip())

            sections_info.append(f"{section_name} (UUID: {section_uuid}):\n" + "\n".join(lines_info))

        template_structure = "\n".join(sections_info)
        
        prompt = f"""You are an expert dental assistant AI analyzing a patient consultation transcript. Your task is to extract relevant information and fill out the dental form template based on the conversation.

TEMPLATE STRUCTURE:
{template_structure}

PATIENT CONVERSATION TRANSCRIPT:
"{transcription}"

INSTRUCTIONS:
1. Analyze the conversation carefully for any information that matches the template fields
2. Extract patient details, symptoms, pain locations, treatments, medications, etc.
3. For tooth numbers, use standard dental numbering (1-32)
4. For anesthesia, use common types like "lidocaine", "nitrous oxide", "general anesthesia", etc.
5. Only provide answers for fields where you found clear information in the conversation
6. If information is unclear or not mentioned, leave that field empty
7. Be precise and use medical terminology appropriately

RESPONSE FORMAT:
Return ONLY a valid JSON object (no markdown, no code blocks, no extra text) with the following structure:
{{
    "template_uuid": "{template_data.get('uuid', '')}",
    "sections": [
        {{
            "uuid": "EXACT_SECTION_UUID_FROM_TEMPLATE",
            "name": "Section Name",
            "lines": [
                {{
                    "uuid": "EXACT_LINE_UUID_FROM_TEMPLATE",
                    "label": "Line Label",
                    "action_items": [
                        {{
                            "uuid": "EXACT_ACTION_ITEM_UUID_FROM_TEMPLATE",
                            "answer": "extracted_value"
                        }}
                    ]
                }}
            ]
        }}
    ]
}}

CRITICAL: 
- Return ONLY the JSON object, no markdown code blocks (```json)
- No explanatory text before or after the JSON
- Use the EXACT UUIDs provided in the template structure above
- Only include sections, lines, and action_items that have clear answers from the conversation
- Do not make assumptions or guess values that aren't explicitly mentioned
- Match the UUIDs exactly as shown in the template structure"""

        return prompt
    
    async def _call_openai_api(self, prompt: str) -> str:
        """
        Make an asynchronous call to OpenAI API.
        
        Args:
            prompt: The formatted prompt for the AI
            
        Returns:
            AI response text
        """
        try:
            # Use asyncio to run the synchronous OpenAI call in a thread pool
            loop = asyncio.get_event_loop()
            client = openai.OpenAI(api_key=self.api_key)
            logger.info(f"Calling OpenAI API with model: {self.model}")
            # logger.info(f"Prompt: {prompt}")
            response = await loop.run_in_executor(
                None,
                lambda: client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert dental assistant AI specialized in analyzing patient consultations and extracting relevant medical information for form completion."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    top_p=0.9,
                    frequency_penalty=0.0,
                    presence_penalty=0.0
                )
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"OpenAI API call failed: {str(e)}")
            raise
    
    def _parse_ai_response(self, response: str, template_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse the AI response and structure it according to the template format.
        
        Args:
            response: Raw AI response
            template_data: Original template structure
            
        Returns:
            Structured sections with guessed answers
        """
        try:
            # Clean the response - remove markdown code blocks if present
            cleaned_response = self._clean_ai_response(response)
            
            # Try to parse JSON response
            ai_data = json.loads(cleaned_response)
            
            # Create UUID mapping from template for validation
            template_uuid_map = self._create_template_uuid_map(template_data)
            
            # Validate and clean the response
            sections = ai_data.get('sections', [])
            validated_sections = []
            
            for section in sections:
                section_uuid = section.get('uuid')
                if not self._is_valid_uuid(section_uuid, template_uuid_map.get('sections', {})):
                    logger.warning(f"Invalid section UUID in AI response: {section_uuid}")
                    continue
                    
                validated_section = {
                    'uuid': section_uuid,
                    'name': section.get('name'),
                    'lines': []
                }
                
                for line in section.get('lines', []):
                    line_uuid = line.get('uuid')
                    if not self._is_valid_uuid(line_uuid, template_uuid_map.get('lines', {})):
                        logger.warning(f"Invalid line UUID in AI response: {line_uuid}")
                        continue
                        
                    validated_line = {
                        'uuid': line_uuid,
                        'label': line.get('label'),
                        'action_items': []
                    }
                    
                    for item in line.get('action_items', []):
                        item_uuid = item.get('uuid')
                        if not self._is_valid_uuid(item_uuid, template_uuid_map.get('action_items', {})):
                            logger.warning(f"Invalid action item UUID in AI response: {item_uuid}")
                            continue
                            
                        if item.get('answer'):  # Only include items with answers
                            validated_line['action_items'].append({
                                'uuid': item_uuid,
                                'answer': item.get('answer')
                            })
                    
                    # Only include lines that have action items with answers
                    if validated_line['action_items']:
                        validated_section['lines'].append(validated_line)
                
                # Only include sections that have lines with answers
                if validated_section['lines']:
                    validated_sections.append(validated_section)
            
            return validated_sections
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response as JSON: {str(e)}")
            logger.error(f"Raw response: {response}")
            logger.error(f"Cleaned response: {cleaned_response}")
            return []
        except Exception as e:
            logger.error(f"Error parsing AI response: {str(e)}")
            return []
    
    def _create_template_uuid_map(self, template_data: Dict[str, Any]) -> Dict[str, Dict[str, bool]]:
        """
        Create a mapping of valid UUIDs from the template for validation.
        
        Args:
            template_data: Template structure
            
        Returns:
            Dictionary mapping UUID types to their valid UUIDs
        """
        uuid_map = {
            'sections': {},
            'lines': {},
            'action_items': {}
        }
        
        for section in template_data.get('sections', []):
            section_uuid = section.get('uuid')
            if section_uuid:
                uuid_map['sections'][section_uuid] = True
                
            for line in section.get('lines', []):
                line_uuid = line.get('uuid')
                if line_uuid:
                    uuid_map['lines'][line_uuid] = True
                    
                for item in line.get('action_items', []):
                    item_uuid = item.get('uuid')
                    if item_uuid:
                        uuid_map['action_items'][item_uuid] = True
        
        return uuid_map
    
    def _is_valid_uuid(self, uuid: str, valid_uuids: Dict[str, bool]) -> bool:
        """
        Check if a UUID is valid according to the template.
        
        Args:
            uuid: UUID to validate
            valid_uuids: Dictionary of valid UUIDs
            
        Returns:
            True if UUID is valid, False otherwise
        """
        return uuid and valid_uuids.get(uuid, False)
    
    def _clean_ai_response(self, response: str) -> str:
        """
        Clean the AI response by removing markdown code blocks and extra whitespace.
        
        Args:
            response: Raw AI response
            
        Returns:
            Cleaned response string
        """
        # Remove markdown code blocks
        if response.startswith('```json'):
            response = response[7:]  # Remove ```json
        elif response.startswith('```'):
            response = response[3:]   # Remove ```
        
        if response.endswith('```'):
            response = response[:-3]  # Remove trailing ```
        
        # Remove extra whitespace and newlines
        response = response.strip()
        
        return response
    
    def _calculate_confidence(self, response: str) -> float:
        """
        Calculate confidence score based on response characteristics.
        
        Args:
            response: AI response text
            
        Returns:
            Confidence score between 0.0 and 1.0
        """
        try:
            # Simple confidence calculation based on response length and structure
            if not response:
                return 0.0
            
            # Check if response contains structured data
            has_json = '{' in response and '}' in response
            has_answers = '"answer"' in response
            
            # Basic confidence scoring
            confidence = 0.5  # Base confidence
            
            if has_json:
                confidence += 0.2
            
            if has_answers:
                confidence += 0.3
            
            # Normalize to 0.0-1.0 range
            return min(1.0, max(0.0, confidence))
            
        except Exception as e:
            logger.error(f"Error calculating confidence: {str(e)}")
            return 0.0


# Global instance for easy access
openai_service = OpenAIService()


async def analyze_dental_transcription(transcription: str, template_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convenience function to analyze dental transcription.
    
    Args:
        transcription: The transcribed conversation text
        template_data: The template structure
        
    Returns:
        Dictionary with guessed answers for template fields
    """
    return await openai_service.analyze_transcription_for_template(transcription, template_data)
