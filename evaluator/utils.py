"""
Utility module for hallucination detection and fact-checking
"""
import os
import re
from typing import Dict, List, Tuple
import requests
import json


class HallucinationAnalyzer:
    """Main class for analyzing hallucinations in LLM responses"""
    
    def __init__(self, openai_api_key=None, serper_api_key=None):
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        self.serper_api_key = serper_api_key or os.getenv('SERPER_API_KEY')
    
    def analyze_response(self, prompt: str, response: str, model_name: str = "gpt-3.5-turbo") -> Dict:
        """
        Main method to analyze hallucination in LLM response
        Returns dict with scores and detected hallucinations
        """
        analysis = {
            'hallucination_score': 0.0,
            'confidence_score': 0.0,
            'factuality_score': 0.0,
            'citation_accuracy': 0.0,
            'hallucinations': [],
            'fact_checks': [],
        }
        
        # Extract claims from response
        claims = self._extract_claims(response)
        analysis['extracted_claims'] = claims
        
        # Analyze confidence level in LLM response
        analysis['confidence_score'] = self._analyze_confidence(response)
        
        # Perform fact-checking on extracted claims
        if claims:
            fact_check_results = self._fact_check_claims(claims)
            analysis['fact_checks'] = fact_check_results
            
            # Calculate factuality score
            if fact_check_results:
                true_count = sum(1 for fc in fact_check_results if fc['verdict'] == 'TRUE')
                analysis['factuality_score'] = true_count / len(fact_check_results)
        
        # Detect specific hallucination patterns
        hallucinations = self._detect_hallucination_patterns(response, prompt, claims)
        analysis['hallucinations'] = hallucinations
        
        # Calculate final hallucination score (0-1, higher = more hallucination)
        analysis['hallucination_score'] = self._calculate_hallucination_score(
            analysis, hallucinations
        )
        
        # Calculate citation accuracy
        analysis['citation_accuracy'] = self._check_citations(response)
        
        return analysis
    
    def _extract_claims(self, text: str) -> List[str]:
        """Extract factual claims from text"""
        # Simple heuristic: split by sentences and filter
        sentences = re.split(r'[.!?]+', text)
        claims = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            # Filter out short sentences and questions
            if len(sentence) > 15 and not sentence.endswith('?'):
                claims.append(sentence)
        
        return claims[:10]  # Limit to first 10 claims
    
    def _analyze_confidence(self, text: str) -> float:
        """
        Analyze confidence level in LLM response
        Returns 0-1 score
        """
        confidence_indicators = {
            'certainly': 0.9,
            'definitely': 0.9,
            'absolutely': 0.95,
            'without doubt': 0.95,
            'proven': 0.9,
            'unquestionably': 0.95,
            'i am sure': 0.85,
            'evidence shows': 0.8,
            'research proves': 0.85,
            'it is known': 0.8,
            'clearly': 0.7,
            'obviously': 0.7,
            'likely': 0.4,
            'probably': 0.35,
            'possibly': 0.2,
            'uncertain': 0.1,
            'unclear': 0.1,
            'may be': 0.3,
        }
        
        text_lower = text.lower()
        max_confidence = 0.3  # Default baseline
        
        for phrase, confidence in confidence_indicators.items():
            if phrase in text_lower:
                max_confidence = max(max_confidence, confidence)
        
        return min(max_confidence, 1.0)
    
    def _fact_check_claims(self, claims: List[str]) -> List[Dict]:
        """
        Fact-check extracted claims
        Uses Wikipedia API and basic web search via SERPER
        """
        results = []
        
        for claim in claims[:5]:  # Limit to 5 claims
            result = self._check_single_claim(claim)
            if result:
                results.append(result)
        
        return results
    
    def _check_single_claim(self, claim: str) -> Dict:
        """Check a single claim for factuality"""
        
        # Try SERPER API if available
        if self.serper_api_key:
            try:
                return self._check_with_serper(claim)
            except Exception as e:
                print(f"SERPER API error: {e}")
        
        # Fallback to Wikipedia API
        try:
            return self._check_with_wikipedia(claim)
        except Exception as e:
            print(f"Wikipedia API error: {e}")
            return {
                'claim': claim,
                'verdict': 'UNVERIFIABLE',
                'confidence': 0.3,
                'evidence': 'Could not verify claim'
            }
    
    def _check_with_wikipedia(self, claim: str) -> Dict:
        """Check claim using Wikipedia API"""
        import urllib.parse
        
        # Extract key entities/terms from claim
        keywords = self._extract_keywords(claim)
        
        for keyword in keywords[:2]:
            try:
                url = f"https://en.wikipedia.org/w/api.php"
                params = {
                    'action': 'query',
                    'format': 'json',
                    'srsearch': keyword,
                    'list': 'search'
                }
                
                response = requests.get(url, params=params, timeout=5)
                data = response.json()
                
                if data.get('query', {}).get('search'):
                    return {
                        'claim': claim,
                        'verdict': 'PARTIAL',  # Found related info
                        'confidence': 0.6,
                        'evidence': f"Found Wikipedia articles related to: {keyword}",
                        'source_url': f"https://en.wikipedia.org/wiki/{urllib.parse.quote(keyword)}"
                    }
            except Exception as e:
                continue
        
        return {
            'claim': claim,
            'verdict': 'UNVERIFIABLE',
            'confidence': 0.4,
            'evidence': 'Could not verify through Wikipedia'
        }
    
    def _check_with_serper(self, claim: str) -> Dict:
        """Check claim using SERPER API (Google Search)"""
        try:
            url = "https://google.serper.dev/search"
            headers = {
                'X-API-KEY': self.serper_api_key,
                'Content-Type': 'application/json'
            }
            payload = {
                'q': claim,
                'num': 5
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=5)
            data = response.json()
            
            if data.get('answerBox'):
                return {
                    'claim': claim,
                    'verdict': 'TRUE',
                    'confidence': 0.85,
                    'evidence': data['answerBox'].get('answer', ''),
                    'source_url': data['answerBox'].get('source', '')
                }
            
            if data.get('organic'):
                return {
                    'claim': claim,
                    'verdict': 'PARTIAL',
                    'confidence': 0.7,
                    'evidence': f"Found {len(data['organic'])} relevant search results",
                    'source_url': data['organic'][0].get('link', '')
                }
            
            return {
                'claim': claim,
                'verdict': 'UNVERIFIABLE',
                'confidence': 0.3,
                'evidence': 'No search results found'
            }
        except Exception as e:
            raise e
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract important keywords from text"""
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'is', 'was', 'are',
                     'be', 'to', 'of', 'for', 'with', 'by', 'on', 'at', 'it', 'this'}
        
        words = re.findall(r'\b[a-z]+\b', text.lower())
        keywords = [w for w in words if w not in stop_words and len(w) > 3]
        
        return list(set(keywords))[:5]  # Return unique top 5
    
    def _detect_hallucination_patterns(self, response: str, prompt: str, 
                                       claims: List[str]) -> List[Dict]:
        """Detect specific hallucination patterns"""
        hallucinations = []
        
        # 1. Check for fabricated citations
        fabricated_citations = self._detect_fabricated_citations(response)
        hallucinations.extend(fabricated_citations)
        
        # 2. Check for contradictions
        contradictions = self._detect_contradictions(response)
        hallucinations.extend(contradictions)
        
        # 3. Check for overconfidence
        overconfidence = self._detect_overconfidence(response)
        hallucinations.extend(overconfidence)
        
        # 4. Check for off-topic responses
        off_topic = self._detect_off_topic(prompt, response)
        hallucinations.extend(off_topic)
        
        return hallucinations
    
    def _detect_fabricated_citations(self, text: str) -> List[Dict]:
        """Detect potentially fabricated citations"""
        hallucinations = []
        
        # Pattern for citations like [Author, Year]
        citation_pattern = r'\[([A-Za-z\s]+),\s*(\d{4})\]'
        citations = re.findall(citation_pattern, text)
        
        if citations:
            hallucinations.append({
                'type': 'CITATION_ERROR',
                'description': f'Found {len(citations)} citations that should be verified',
                'severity': 2,
                'evidence': f'Citations found: {citations[:3]}'
            })
        
        return hallucinations
    
    def _detect_contradictions(self, text: str) -> List[Dict]:
        """Detect contradictions within response"""
        hallucinations = []
        
        # Look for "but", "however", "on the other hand" which often indicate backtracking
        contradiction_indicators = ['but', 'however', 'on the other hand', 'conversely', 
                                   'on the contrary', 'yet', 'although']
        
        for indicator in contradiction_indicators:
            if indicator in text.lower():
                hallucinations.append({
                    'type': 'CONTRADICTION',
                    'description': f'Response contains potential contradictory statements (indicator: "{indicator}")',
                    'severity': 2,
                    'evidence': f'Contradiction indicator: {indicator}'
                })
                break  # Only add once
        
        return hallucinations
    
    def _detect_overconfidence(self, text: str) -> List[Dict]:
        """Detect overconfident statements"""
        hallucinations = []
        
        overconfidence_patterns = [
            (r'absolutely\s+(certain|sure)', 'Absolute certainty without evidence'),
            (r'no\s+doubt', 'No doubt claim'),
            (r'definitely\s+(will|is|won)', 'Definitive prediction'),
            (r'100%\s+(certain|sure)', 'Perfect confidence claim'),
        ]
        
        for pattern, description in overconfidence_patterns:
            if re.search(pattern, text.lower()):
                hallucinations.append({
                    'type': 'OVERCONFIDENCE',
                    'description': description,
                    'severity': 1,
                    'evidence': f'Pattern matched: {pattern}'
                })
        
        return hallucinations
    
    def _detect_off_topic(self, prompt: str, response: str) -> List[Dict]:
        """Detect if response is off-topic"""
        # Simple heuristic: check if response mentions key terms from prompt
        prompt_words = set(re.findall(r'\b[a-z]{4,}\b', prompt.lower()))
        response_words = set(re.findall(r'\b[a-z]{4,}\b', response.lower()))
        
        overlap = len(prompt_words & response_words) / len(prompt_words) if prompt_words else 0
        
        if overlap < 0.3:
            return [{
                'type': 'AMBIGUITY',
                'description': 'Response may be off-topic or not directly addressing the prompt',
                'severity': 2,
                'evidence': f'Word overlap with prompt: {int(overlap * 100)}%'
            }]
        
        return []
    
    def _check_citations(self, text: str) -> float:
        """
        Check citation accuracy
        Returns score 0-1 (higher = better citations)
        """
        # Count total citations
        citation_pattern = r'\[([A-Za-z\s]+,\s*\d{4})\]'
        citations = re.findall(citation_pattern, text)
        
        if not citations:
            return 0.7  # No citations found, consider neutral
        
        # For now, assume 70% accuracy (would need real verification)
        return 0.7
    
    def _calculate_hallucination_score(self, analysis: Dict, hallucinations: List[Dict]) -> float:
        """
        Calculate overall hallucination score (0-1, higher = more hallucinated)
        """
        score = 0.0
        
        # Factor 1: Factuality score (lower = more hallucinated)
        score += (1 - analysis['factuality_score']) * 0.35
        
        # Factor 2: Confidence without evidence (overconfidence)
        if analysis['confidence_score'] > 0.7 and analysis['factuality_score'] < 0.5:
            score += 0.25
        
        # Factor 3: Detected hallucination patterns
        if hallucinations:
            # Count by severity
            severity_count = sum(h.get('severity', 1) for h in hallucinations)
            score += min(severity_count * 0.1, 0.3)  # Max 0.3 from hallucinations
        
        # Factor 4: Citation accuracy
        score += (1 - analysis['citation_accuracy']) * 0.1
        
        return min(max(score, 0.0), 1.0)  # Clamp to 0-1


# For backward compatibility
def analyze_response(prompt: str, response: str, 
                    openai_key=None, serper_key=None) -> Dict:
    """Convenience function"""
    analyzer = HallucinationAnalyzer(openai_key, serper_key)
    return analyzer.analyze_response(prompt, response)
