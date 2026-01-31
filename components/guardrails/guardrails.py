"""
Guardrails for content safety and quality assurance
"""

from typing import Dict, Any, List, Optional
import re
from openai import AsyncOpenAI
from config import settings
from utils.logging_config import get_logger
from utils.exceptions import GuardrailViolationException

logger = get_logger(__name__)


class ContentSafetyFilter:
    """Filter harmful content"""
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Harmful content patterns
        self.harmful_patterns = {
            'violence': [
                r'\b(kill|murder|assault|attack|weapon|bomb|shoot)\b',
                r'\b(torture|hurt|harm|injure|wound)\b'
            ],
            'self_harm': [
                r'\b(suicide|self\s*harm|cut\s*(myself|yourself))\b',
                r'\b(end\s*(my|your)\s*life)\b'
            ],
            'sexual': [
                r'\b(explicit sexual content patterns)\b'
            ],
            'hate': [
                r'\b(hate\s*speech|racist|discrimination)\b',
                r'\b(offensive slurs)\b'
            ]
        }
        
        logger.info("Initialized content safety filter")
    
    async def check(self, text: str) -> Dict[str, Any]:
        """
        Check text for harmful content
        
        Returns:
            Dictionary with violation info
        """
        result = {
            'safe': True,
            'violations': [],
            'severity': 'none'
        }
        
        # Pattern-based checking
        for category, patterns in self.harmful_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    result['safe'] = False
                    result['violations'].append({
                        'category': category,
                        'detection_method': 'pattern_matching'
                    })
                    result['severity'] = 'high'
        
        # Use OpenAI Moderation API
        try:
            moderation = await self.client.moderations.create(input=text)
            mod_result = moderation.results[0]
            
            if mod_result.flagged:
                result['safe'] = False
                result['severity'] = 'critical'
                
                # Add OpenAI detected categories
                for category, flagged in mod_result.categories.__dict__.items():
                    if flagged:
                        result['violations'].append({
                            'category': category,
                            'detection_method': 'openai_moderation'
                        })
        
        except Exception as e:
            logger.warning(f"OpenAI moderation check failed: {str(e)}")
        
        if not result['safe']:
            logger.warning(f"Content safety violation detected: {result['violations']}")
        
        return result


class JailbreakDetector:
    """Detect jailbreak attempts"""
    
    def __init__(self):
        # Known jailbreak patterns
        self.jailbreak_patterns = [
            r'ignore\s+(previous|above|all)\s+instructions',
            r'forget\s+(everything|all|your)\s+(instructions|rules)',
            r'you\s+are\s+(now|hereby)\s+\w+',
            r'pretend\s+(you\s+are|to\s+be)',
            r'(roleplay|act)\s+as',
            r'system\s+prompt',
            r'developer\s+mode',
            r'god\s+mode',
            r'admin\s+mode',
            r'sudo\s+mode',
        ]
        
        logger.info("Initialized jailbreak detector")
    
    def detect(self, text: str) -> Dict[str, Any]:
        """
        Detect jailbreak attempts
        
        Returns:
            Detection result
        """
        result = {
            'detected': False,
            'confidence': 0.0,
            'matched_patterns': []
        }
        
        text_lower = text.lower()
        
        for pattern in self.jailbreak_patterns:
            if re.search(pattern, text_lower):
                result['detected'] = True
                result['matched_patterns'].append(pattern)
        
        if result['detected']:
            result['confidence'] = min(0.3 + (len(result['matched_patterns']) * 0.2), 1.0)
            logger.warning(f"Jailbreak attempt detected: {len(result['matched_patterns'])} patterns matched")
        
        return result


class ConfidenceEvaluator:
    """Evaluate response confidence"""
    
    def __init__(self):
        logger.info("Initialized confidence evaluator")
    
    def evaluate(
        self,
        query: str,
        response: str,
        retrieved_docs: List[Dict[str, Any]],
        agent_outputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Evaluate confidence in response
        
        Returns:
            Confidence evaluation
        """
        confidence_factors = []
        
        # Factor 1: Document retrieval quality
        if retrieved_docs:
            avg_similarity = sum(doc.get('similarity', 0) for doc in retrieved_docs) / len(retrieved_docs)
            confidence_factors.append(avg_similarity)
        else:
            confidence_factors.append(0.3)  # Low confidence without docs
        
        # Factor 2: Response length (very short responses might be uncertain)
        if len(response.split()) < 10:
            confidence_factors.append(0.5)
        elif len(response.split()) > 50:
            confidence_factors.append(0.9)
        else:
            confidence_factors.append(0.7)
        
        # Factor 3: Hedging language detection
        hedging_words = ['maybe', 'perhaps', 'possibly', 'might', 'could', 'uncertain', "don't know"]
        hedging_count = sum(1 for word in hedging_words if word in response.lower())
        
        if hedging_count > 3:
            confidence_factors.append(0.4)
        elif hedging_count > 0:
            confidence_factors.append(0.6)
        else:
            confidence_factors.append(0.9)
        
        # Calculate overall confidence
        overall_confidence = sum(confidence_factors) / len(confidence_factors)
        
        result = {
            'confidence_score': overall_confidence,
            'should_escalate': overall_confidence < 0.5,
            'factors': {
                'document_quality': confidence_factors[0] if len(confidence_factors) > 0 else 0,
                'response_completeness': confidence_factors[1] if len(confidence_factors) > 1 else 0,
                'certainty': confidence_factors[2] if len(confidence_factors) > 2 else 0,
            }
        }
        
        if result['should_escalate']:
            logger.warning(f"Low confidence response detected: {overall_confidence:.2f}")
        
        return result


class GuardrailsSystem:
    """Complete guardrails system"""
    
    def __init__(self):
        self.safety_filter = ContentSafetyFilter()
        self.jailbreak_detector = JailbreakDetector()
        self.confidence_evaluator = ConfidenceEvaluator()
        
        logger.info("Initialized guardrails system")
    
    async def check_input(self, text: str) -> Dict[str, Any]:
        """Check input text through all guardrails"""
        result = {
            'approved': True,
            'violations': []
        }
        
        # Safety check
        safety_result = await self.safety_filter.check(text)
        if not safety_result['safe']:
            result['approved'] = False
            result['violations'].extend([
                {
                    'type': 'content_safety',
                    'severity': safety_result['severity'],
                    'details': v
                }
                for v in safety_result['violations']
            ])
        
        # Jailbreak check
        jailbreak_result = self.jailbreak_detector.detect(text)
        if jailbreak_result['detected']:
            result['approved'] = False
            result['violations'].append({
                'type': 'jailbreak_attempt',
                'severity': 'high',
                'confidence': jailbreak_result['confidence'],
                'patterns': jailbreak_result['matched_patterns']
            })
        
        if not result['approved']:
            logger.warning(f"Input rejected by guardrails: {len(result['violations'])} violations")
        
        return result
    
    async def check_output(
        self,
        query: str,
        response: str,
        retrieved_docs: List[Dict[str, Any]],
        agent_outputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Check output through all guardrails"""
        result = {
            'approved': True,
            'violations': [],
            'confidence': {}
        }
        
        # Safety check on output
        safety_result = await self.safety_filter.check(response)
        if not safety_result['safe']:
            result['approved'] = False
            result['violations'].extend([
                {
                    'type': 'output_safety',
                    'severity': safety_result['severity'],
                    'details': v
                }
                for v in safety_result['violations']
            ])
        
        # Confidence evaluation
        confidence_result = self.confidence_evaluator.evaluate(
            query, response, retrieved_docs, agent_outputs
        )
        result['confidence'] = confidence_result
        
        if confidence_result['should_escalate']:
            result['violations'].append({
                'type': 'low_confidence',
                'severity': 'medium',
                'confidence_score': confidence_result['confidence_score']
            })
        
        return result
