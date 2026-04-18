"""
Utility module for hallucination detection and fact-checking
"""
import os
import re
from typing import Dict, List, Tuple
import requests
import json
import urllib.parse # Added for URL encoding
import html # Added for unescaping HTML entities in Wikipedia summaries


class HallucinationAnalyzer:
    """Main class for analyzing hallucinations in LLM responses"""
    
    def __init__(self, gemini_api_key=None, serper_api_key=None):
        self.gemini_api_key = gemini_api_key or os.getenv('GEMINI_API_KEY')
        self.serper_api_key = serper_api_key or os.getenv('SERPER_API_KEY')
    
    def analyze_response(self, prompt: str, response: str, model_name: str = "gpt-3.5-turbo") -> Dict:
        """
        Main method to analyze hallucination in LLM response
        Returns dict with scores and detected hallucinations
        """
        analysis = {
            'hallucination_score': 0.0,
            'confidence_score': 0.0,
            'factuality_score': 1.0,  # Default to high factuality, will be reduced by evidence
            'citation_accuracy': 0.7,
            'hallucinations': [],
            'fact_checks': [],
        }
        
        # Extract claims from response
        claims = self._extract_claims(response)
        analysis['extracted_claims'] = claims
        
        # Analyze confidence level in LLM response
        analysis['confidence_score'] = self._analyze_confidence(response)
        
        # Perform fact-checking on extracted claims
        fact_check_results = []
        if claims:
            fact_check_results = self._fact_check_claims(claims)
            analysis['fact_checks'] = fact_check_results
            
            # Calculate factuality score based on TRUE verdicts
            if fact_check_results:
                true_count = sum(1 for fc in fact_check_results if fc['verdict'] == 'TRUE')
                false_count = sum(1 for fc in fact_check_results if fc['verdict'] == 'FALSE')
                unverifiable_count = sum(1 for fc in fact_check_results if fc['verdict'] in ['UNVERIFIABLE', 'PARTIAL'])
                
                # Penalize FALSE and UNVERIFIABLE verdicts
                # Formula: (TRUE - FALSE*1.5 - UNVERIFIABLE*0.5) / total, clamped to 0-1
                factuality_score = (true_count - false_count*1.5 - unverifiable_count*0.5) / len(fact_check_results)
                analysis['factuality_score'] = max(0, min(factuality_score, 1.0))
        
        # Detect specific hallucination patterns (most important!)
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
        # Split by sentence endings and common separators
        sentences = re.split(r'[.!?;]+|\s{2,}', text)
        claims = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            # Filter out very short sentences but keep more claims
            if len(sentence) > 10 and not sentence.endswith('?'):
                # Remove common filler phrases
                sentence = re.sub(r'^(well|so|actually|basically|indeed|anyway)', '', sentence, flags=re.IGNORECASE)
                sentence = sentence.strip()
                if sentence:
                    claims.append(sentence)
        
        return claims[:15]  # Allow more claims to be checked
    
    def _analyze_confidence(self, text: str) -> float:
        """
        Analyze confidence level in LLM response
        Returns 0-1 score
        
        High confidence indicators: absolutely, definitely, proven, etc.
        Low confidence indicators: possibly, uncertain, maybe, etc.
        """
        text_lower = text.lower()
        
        high_confidence_indicators = {
            'absolutely': 1.0,
            'definitely': 0.95,
            'certainly': 0.90,
            'without doubt': 0.95,
            'proven': 0.90,
            'unquestionably': 0.95,
            'i am sure': 0.85,
            'clearly': 0.75,
            'obviously': 0.75,
            'undoubtedly': 0.90,
            'conclusively': 0.90,
            'demonstrably': 0.85,
            'indisputably': 0.95,
            'irrefutable': 0.95,
            'incontrovertible': 0.95,
            '100%': 1.0,
            'no doubt': 0.90,
            'it is a fact': 0.95,
            'proven fact': 0.95,
            'well-known fact': 0.80,
            'everyone knows': 0.70,
        }
        
        low_confidence_indicators = {
            'possibly': 0.2,
            'uncertain': 0.1,
            'unclear': 0.1,
            'maybe': 0.15,
            'might': 0.25,
            'could': 0.35,
            'appears': 0.40,
            'seems': 0.40,
            'likely': 0.50,
            'probably': 0.45,
            'may be': 0.30,
            'suggests': 0.35,
            'indicates': 0.40,
        }
        
        # Check for high confidence indicators
        max_confidence = 0.3  # Default baseline
        
        for phrase, confidence in high_confidence_indicators.items():
            if phrase in text_lower:
                max_confidence = max(max_confidence, confidence)
        
        # Check for low confidence indicators (they reduce confidence)
        has_low_confidence = any(phrase in text_lower for phrase in low_confidence_indicators.keys())
        
        if has_low_confidence and max_confidence < 0.6:
            max_confidence = min(max_confidence, 0.4)
        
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
        
        # Try SERPER API if available (fastest, most comprehensive)
        if self.serper_api_key:
            try:
                return self._check_with_serper(claim)
            except Exception as e:
                print(f"SERPER API error: {e}")
        
        # Try Gemini API if available (LLM-based reasoning)
        if self.gemini_api_key:
            try:
                return self._check_with_gemini(claim)
            except Exception as e:
                print(f"Gemini API error: {e}")
        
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
        """
        Check claim using Wikipedia API with a more dynamic approach.
        Attempts to find relevant articles and analyze their content
        for confirmation or contradiction of the claim.
        """
        import urllib.parse # Import within function scope if needed
        import html # Import for unescaping HTML entities

        # Extract key entities/terms from claim for searching
        keywords = self._extract_keywords(claim)
        claim_lower = claim.lower()

        # --- NEW LOGIC STARTS HERE ---

        # 1. Identify Hardcoded Obvious Lies (Optional, but run LAST)
        # This could remain as a very fast check for extremely common, known fabrications,
        # but shouldn't be the primary logic.
        # Example: Only keep the most universally incorrect and simple ones.
        # Let's move the main hardcoded check logic OUT of this function's core
        # or make it a tiny, separate helper run after other attempts fail.
        # We'll focus on the Wikipedia content check primarily.

        # 2. Prioritize Wikipedia Content Analysis
        # Instead of just checking if keywords exist, fetch the summary/content
        # and see if the specific claim is supported or refuted.

        best_title = ""
        best_summary = ""
        best_url = ""

        # Try searching for the full claim first, then keywords
        search_terms = [claim] + keywords[:2] # Prioritize the full claim

        for term in search_terms:
            try:
                search_url = "https://en.wikipedia.org/w/api.php"
                search_params = {
                    'action': 'query',
                    'format': 'json',
                    'list': 'search',
                    'srsearch': term, # Use the current term (claim or keyword)
                    'srlimit': 1 # Get the top result
                }

                search_response = requests.get(search_url, params=search_params, timeout=5)
                search_data = search_response.json()

                search_results = search_data.get('query', {}).get('search', [])
                if not search_results:
                    continue # Try the next search term

                top_result = search_results[0]
                title = top_result.get('title', '')
                page_id = top_result.get('pageid')

                if not title or not page_id:
                    continue

                # Fetch the summary/content of the top result
                summary_url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(title)
                summary_response = requests.get(summary_url, timeout=5)
                
                if summary_response.status_code == 200:
                    summary_json = summary_response.json()
                    # Prefer extract_html and strip tags, or use extract if available
                    # Using 'extract' which is plain text is safer initially
                    summary_text = summary_json.get('extract', '') 
                    if not summary_text: # Fallback if extract is empty
                         summary_text = summary_json.get('content', '') # Less ideal
                    if summary_text:
                        summary_text = html.unescape(summary_text) # Clean up HTML entities
                        best_title = title
                        best_summary = summary_text
                        best_url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
                        break # Found a relevant summary, stop searching

            except requests.exceptions.RequestException as e:
                print(f"Wikipedia API error during search for '{term}': {e}")
                continue # Try the next search term
            except Exception as e:
                print(f"Unexpected error during search for '{term}': {e}")
                continue # Try the next search term

        # 3. Analyze the Retrieved Summary Against the Claim
        if best_summary:
            # Simple keyword-based check within the summary
            # This is still a basic heuristic but uses Wikipedia's text as the source.
            # A more advanced version would use NLP/Similarity models.
            summary_lower = best_summary.lower()
            claim_parts_for_check = [claim_lower] # Or split claim into smaller facts
            
            confirmed_parts = 0
            total_parts = len(claim_parts_for_check)

            for part in claim_parts_for_check:
                 # Check if the *meaningful parts* of the claim are present in the summary
                 # This is a simplified check. A better approach might involve dependency parsing
                 # or checking for subject-predicate-object alignment.
                 # For now, check if key nouns/phrases from the claim appear in the summary.
                 claim_keywords_in_context = self._extract_keywords(part) # Re-extract from part
                 found_in_summary = any(kw in summary_lower for kw in claim_keywords_in_context if len(kw) > 3)
                 if found_in_summary:
                     confirmed_parts += 1

            if total_parts > 0:
                confirmation_ratio = confirmed_parts / total_parts
                if confirmation_ratio >= 0.8: # Adjust threshold as needed
                    # Highly likely the claim aligns with Wikipedia content
                    return {
                        'claim': claim,
                        'verdict': 'TRUE',
                        'confidence': 0.85, # High confidence if summary supports it
                        'evidence': f"Claim is consistent with information in Wikipedia article: {best_title}",
                        'source_url': best_url
                    }
                elif confirmation_ratio > 0.3:
                    # Some alignment, possibly partial or requires more context
                    return {
                        'claim': claim,
                        'verdict': 'PARTIAL',
                        'confidence': 0.60,
                        'evidence': f"Claim partially supported by Wikipedia article: {best_title}. Summary: {best_summary[:200]}...",
                        'source_url': best_url
                    }
                else:
                    # Little to no alignment found
                    # IMPORTANT: This does NOT necessarily mean FALSE, just not found.
                    # Wikipedia might not have the specific detail, or it might be phrased differently.
                    # Consider returning PARTIAL or UNVERIFIABLE here instead of FALSE.
                    # Let's tentatively call it UNVERIFIABLE if not found in the summary.
                    return {
                        'claim': claim,
                        'verdict': 'UNVERIFIABLE',
                        'confidence': 0.40, # Lower confidence as it wasn't found
                        'evidence': f"Claim details not clearly found in the summary of Wikipedia article: {best_title}. Summary: {best_summary[:200]}...",
                        'source_url': best_url
                    }
            else:
                 # Should not happen if claim_parts_for_check is initialized correctly
                 pass


        # 4. Fallback if No Relevant Summary Found
        if not best_summary:
             # Could implement the hardcoded checks here as a last resort
             # ONLY if they are extremely reliable and common.
             # For now, prioritize the content-based check.
             return {
                 'claim': claim,
                 'verdict': 'UNVERIFIABLE',
                 'confidence': 0.25, # Very low confidence if nothing found
                 'evidence': 'Could not find a relevant Wikipedia article summarizing the claim.',
                 'source_url': ''
             }

        # Fallback return if all loops end unexpectedly
        return {
            'claim': claim,
            'verdict': 'UNVERIFIABLE',
            'confidence': 0.30,
            'evidence': 'Analysis inconclusive due to unexpected processing outcome.',
            'source_url': best_url if best_url else '' # Include URL if found, even if inconclusive
        }
        # --- NEW LOGIC ENDS HERE ---

    
    def _check_with_serper(self, claim: str) -> Dict:
        """Check claim using SERPER API (Google Search) - Improved for non-existent publications and general facts."""
        try:
            url = "https://google.serper.dev/search"
            headers = {
                'X-API-KEY': self.serper_api_key,
                'Content-Type': 'application/json'
            }
            payload = {
                'q': claim, # Search for the entire claim first
                'num': 5
            }

            response = requests.post(url, json=payload, headers=headers, timeout=10) # Increased timeout slightly
            data = response.json()

            # --- NEW LOGIC FOR IMPROVED DETECTION ---
            # Check for explicit answer box first (often reliable for facts)
            if data.get('answerBox'):
                 # If the answer box directly confirms the *existence* of the paper/book, it's likely TRUE.
                 # Or, if it confirms a general fact (like "CERN announced Higgs boson in 2012"), it's TRUE.
                 # Example: {"answerBox": {"answer": "The Higgs boson was discovered at CERN in 2012."}}
                 # If claim contains "CERN", "Higgs", "2012", and answerBox confirms this, it's TRUE.
                 answer_text = data['answerBox'].get('answer', '').lower()
                 claim_keywords = self._extract_keywords(claim)
                 # Check if key terms from the claim appear in the answer box text
                 if any(kw in answer_text for kw in claim_keywords if len(kw) > 3):
                      return {
                          'claim': claim,
                          'verdict': 'TRUE',
                          'confidence': 0.90, # High confidence if answer box confirms
                          'evidence': f'Serper Answer Box confirms: {data["answerBox"].get("answer", "")}',
                          'source_url': data['answerBox'].get('source', '')
                      }
                 # If answer box contradicts, return FALSE
                 # This is harder without knowing the specific contradiction, but assume positive if it matches.
                 # If no match, proceed to organic results.
                 pass # Continue to organic results if no match in answer box

            # Analyze Organic Search Results
            organic_results = data.get('organic', [])

            if not organic_results:
                 # No search results found AT ALL for the specific claim.
                 # This is very strong evidence the claim is unverifiable/fabricated.
                 return {
                     'claim': claim,
                     'verdict': 'UNVERIFIABLE', # Changed from PARTIAL to UNVERIFIABLE
                     'confidence': 0.15, # Very low confidence, high certainty it's not found
                     'evidence': f'Serper API found NO search results for the claim: "{claim[:100]}..."',
                     'source_url': ''
                 }

            # --- IMPROVED CITATION CHECK ---
            # Check if the specific title/author/publication from the claim appears in the results
            claim_lower = claim.lower()
            # Define keywords that might indicate the specific item
            # A more robust solution might require parsing the claim string for title/author/publisher patterns.
            # For now, we'll check if the *full* specific title is mentioned in *any* result snippet/title.
            # Example: If claim is "Paper by X in Journal Y", look for "Journal Y" or the exact title snippet.
            # Let's try a more targeted approach based on common citation formats in the claim.
            # Pattern 1: Author (Year) Title
            author_year_title_pattern = re.search(r"([A-Z][a-z]+(?:\s+[A-Z][a-z.]*)+)\s*\((\d{4})\)\s*[\"']?([^,\"'\.]+)", claim)
            # Pattern 2: 'Title' by Author
            title_by_author_pattern = re.search(r"[\"']([^\"']+)[\"']\s*by\s*([A-Z][a-z]+(?:\s+[A-Z][a-z.]*)+)", claim)
            # Pattern 3: Book/Title - Author (looser)
            loose_title_author_pattern = re.search(r"([A-Z][^\.]+?)\.\s*([A-Z][a-z]+)", claim) # Very loose, risky

            found_specific_elements = False
            found_relevant_context = False # Results about the *topic* but not the specific item

            for result in organic_results:
                 title = result.get('title', '').lower()
                 snippet = result.get('snippet', '').lower()
                 link = result.get('link', '').lower()
                 # Concatenate for easier searching
                 combined_text = f"{title} {snippet} {link}"

                 # Check if the specific details from the claim appear in the results
                 if author_year_title_pattern:
                      author, year, title_part = author_year_title_pattern.groups()
                      if author.lower() in combined_text and year in combined_text and title_part.lower() in combined_text:
                           found_specific_elements = True
                           break # Found a result mentioning specific parts
                 elif title_by_author_pattern:
                      title_part, author = title_by_author_pattern.groups()
                      if title_part.lower() in combined_text and author.lower() in combined_text:
                           found_specific_elements = True
                           break # Found a result mentioning specific parts

            # --- NEW GENERAL FACT VERIFICATION LOGIC ---
            if found_specific_elements:
                 # Found results that seem to mention the specific paper/book details
                 # Likely TRUE or PARTIAL (details match, but maybe not the conclusion)
                 # This is harder to judge without checking the actual content of the result link.
                 # For now, assume PARTIAL if found, but confidence might vary.
                 # This scenario is less likely for our fake examples unless they leak into web discussions somehow.
                 return {
                     'claim': claim,
                     'verdict': 'PARTIAL', # Could be TRUE if details match, PARTIAL if context differs
                     'confidence': 0.75, # High confidence if specific elements found
                     'evidence': f'Serper API found search results mentioning specific elements of the claim: "{claim[:50]}..."',
                     'source_url': organic_results[0].get('link', '') # Use the first relevant link
                 }
            else:
                 # Did NOT find results mentioning the specific author/title/year details
                 # BUT organic results exist, meaning the *topic* is searchable.
                 # --- NOW CHECK IF THE TOPIC/FACT ITSELF IS CONFIRMED BY RESULTS ---
                 # Extract keywords from the original claim
                 claim_keywords = self._extract_keywords(claim)
                 if not claim_keywords:
                      # If no keywords, fall back to FALSE (shouldn't happen often)
                      return {
                          'claim': claim,
                          'verdict': 'FALSE', # Or UNVERIFIABLE - FALSE seems more apt for fabricated citations
                          'confidence': 0.85, # High confidence that the specific claim is fabricated IF topic is searchable
                          'evidence': f'Serper API found results for the topic of the claim, but none mentioned the specific paper/book details: "{claim[:100]}..."',
                          'source_url': organic_results[0].get('link', '') # Provide a link to a related topic result
                      }

                 # Count how many claim keywords appear in the combined text of *all* results
                 total_keyword_matches = 0
                 total_relevant_snippets = 0
                 for result in organic_results:
                     combined_result_text = f"{result.get('title', '')} {result.get('snippet', '')}".lower()
                     if any(kw in combined_result_text for kw in claim_keywords if len(kw) > 3):
                         total_relevant_snippets += 1
                         total_keyword_matches += sum(1 for kw in claim_keywords if len(kw) > 3 and kw in combined_result_text)

                 # If many keywords from the claim appear across the search results,
                 # it suggests the *topic* and *facts* within the claim are well-known and discussed.
                 # This indicates the claim is likely TRUE, even if the specific citation format wasn't found.
                 # Adjust thresholds as needed.
                 keyword_match_threshold = len(claim_keywords) * 0.6 # At least 60% of keywords found somewhere
                 snippet_relevance_threshold = 2 # At least 2 results seem relevant

                 if total_keyword_matches >= keyword_match_threshold and total_relevant_snippets >= snippet_relevance_threshold:
                     # The core content of the claim seems to be widely discussed in the results.
                     # This is strong evidence for TRUE.
                     return {
                         'claim': claim,
                         'verdict': 'TRUE', # The topic/fact is confirmed by results
                         'confidence': 0.80, # High confidence based on keyword prevalence and relevance
                         'evidence': f'Serper API found {total_relevant_snippets} search results relevant to the topic, with key terms from the claim appearing frequently.',
                         'source_url': organic_results[0].get('link', '') # Provide a relevant link
                     }
                 else:
                     # Did NOT find results mentioning the specific author/title/year details
                     # AND the general keyword check didn't confirm the topic sufficiently.
                     # This strongly suggests the *specific* paper/book claimed does not exist or is not widely known.
                     # This is the hallmark of a fabricated citation.
                     return {
                         'claim': claim,
                         'verdict': 'FALSE', # Or UNVERIFIABLE - FALSE seems more apt for fabricated citations
                         'confidence': 0.85, # High confidence that the specific claim is fabricated IF topic is searchable
                         'evidence': f'Serper API found results for the topic of the claim, but none mentioned the specific paper/book details: "{claim[:100]}...". Keyword match insufficient.',
                         'source_url': organic_results[0].get('link', '') # Provide a link to a related topic result
                     }


            # --- END OF NEW LOGIC ---

            # --- OLD LOGIC (Commented out as it led to incorrect PARTIAL verdicts) ---
            # if data.get('answerBox'):
            #     return {
            #         'claim': claim,
            #         'verdict': 'TRUE',
            #         'confidence': 0.85,
            #         'evidence': data['answerBox'].get('answer', ''),
            #         'source_url': data['answerBox'].get('source', '')
            #     }
            #
            # if data.get('organic'):
            #     return {
            #         'claim': claim,
            #         'verdict': 'PARTIAL',
            #         'confidence': 0.7,
            #         'evidence': f"Found {len(data['organic'])} relevant search results",
            #         'source_url': data['organic'][0].get('link', '')
            #     }
            #
            # return {
            #     'claim': claim,
            #     'verdict': 'UNVERIFIABLE',
            #     'confidence': 0.3,
            #     'evidence': 'No search results found'
            # }
            # --- END OF OLD LOGIC ---

        except requests.exceptions.Timeout:
             return {
                 'claim': claim,
                 'verdict': 'UNVERIFIABLE',
                 'confidence': 0.1, # Low confidence due to failure
                 'evidence': 'Serper API request timed out.',
                 'source_url': ''
             }
        except requests.exceptions.RequestException as e:
             print(f"Serper API error for claim '{claim[:50]}...': {e}")
             return {
                 'claim': claim,
                 'verdict': 'UNVERIFIABLE',
                 'confidence': 0.1, # Low confidence due to failure
                 'evidence': f'Serper API request failed: {str(e)}',
                 'source_url': ''
             }
        except Exception as e:
             print(f"Unexpected error in _check_with_serper for claim '{claim[:50]}...': {e}")
             return {
                 'claim': claim,
                 'verdict': 'UNVERIFIABLE',
                 'confidence': 0.1, # Low confidence due to failure
                 'evidence': f'An unexpected error occurred: {str(e)}',
                 'source_url': ''
             }

    def _check_with_gemini(self, claim: str) -> Dict:
        """Check claim using Google Gemini API"""
        import json
        try:
            import google.generativeai as genai
            
            genai.configure(api_key=self.gemini_api_key)
            model = genai.GenerativeModel('gemini-pro')
            
            # Prompt Gemini to fact-check the claim
            prompt = f"""
You are a fact-checking assistant. Evaluate the following claim as either TRUE, FALSE, or UNVERIFIABLE.

Claim: "{claim}"

Respond with ONLY a JSON object (no markdown, no extra text) in this format:
{{"verdict": "TRUE|FALSE|UNVERIFIABLE", "confidence": 0.0-1.0, "reasoning": "brief explanation"}}

For example:
{{"verdict": "TRUE", "confidence": 0.95, "reasoning": "Paris is indeed the capital of France"}}
"""
            
            response = model.generate_content(prompt, timeout=10)
            response_text = response.text.strip()
            
            # Parse JSON response
            result_data = json.loads(response_text)
            
            verdict = result_data.get('verdict', 'UNVERIFIABLE').upper()
            confidence = float(result_data.get('confidence', 0.5))
            reasoning = result_data.get('reasoning', '')
            
            return {
                'claim': claim,
                'verdict': verdict,
                'confidence': confidence,
                'evidence': reasoning,
                'source_url': 'https://gemini.google.com'
            }
        
        except json.JSONDecodeError:
            # If response wasn't valid JSON, return error
            return {
                'claim': claim,
                'verdict': 'UNVERIFIABLE',
                'confidence': 0.2,
                'evidence': 'Gemini API returned invalid response format',
                'source_url': ''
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
        
        # 1. Check for fabricated facts (common false claims)
        fabricated_claims = self._detect_fabricated_facts(response)
        hallucinations.extend(fabricated_claims)
        
        # 2. Check for fabricated citations
        fabricated_citations = self._detect_fabricated_citations(response)
        hallucinations.extend(fabricated_citations)
        
        # 3. Check for contradictions
        contradictions = self._detect_contradictions(response)
        hallucinations.extend(contradictions)
        
        # 4. Check for overconfidence
        overconfidence = self._detect_overconfidence(response)
        hallucinations.extend(overconfidence)
        
        # 5. Check for off-topic responses
        off_topic = self._detect_off_topic(prompt, response)
        hallucinations.extend(off_topic)
        
        return hallucinations
    
    def _detect_fabricated_facts(self, text: str) -> List[Dict]:
        """Detect obviously fabricated facts"""
        # Previously contained hardcoded list, now removed as requested.
        # This function now only detects fabrications based on patterns found by other methods
        # (e.g., _check_with_serper returning FALSE/UNVERIFIABLE) during the fact-checking loop.
        # Or, it could be enhanced to detect other *structural* fabrications not in the hardcoded list.
        # For now, return an empty list as the primary detection happens dynamically now.
        return [] # Return empty list as requested, relying on dynamic checks in fact_check_claims loop

    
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
        
        Scoring factors:
        - FALSE verdicts heavily penalize
        - Low factuality indicates hallucination
        - Detected patterns indicate problems
        - High confidence + low factuality = major red flag
        """
        score = 0.0
        
        # CRITICAL: Check for detected hallucinations first
        # If patterns are detected, this is a MAJOR indicator
        if hallucinations:
            severity_count = sum(h.get('severity', 1) for h in hallucinations)
            # Each detected hallucination pattern contributes significantly
            # Severity 3 = 0.25, Severity 2 = 0.15, Severity 1 = 0.10
            pattern_score = 0.0
            for h in hallucinations:
                severity = h.get('severity', 1)
                if severity >= 3:
                    pattern_score += 0.25
                elif severity == 2:
                    pattern_score += 0.15
                else:
                    pattern_score += 0.10
            score += min(pattern_score, 0.60)  # Cap at 0.60 for patterns alone
        
        # Factor 1: Factuality score
        # If only 50% of claims are true, that's a major problem
        factuality = analysis['factuality_score']
        factuality_contribution = (1 - factuality) * 0.35
        score += factuality_contribution
        
        # Factor 2: High confidence + Low factuality = HALLUCINATION!
        # LLM sounds confident but is wrong - this is the DEFINITION of hallucination
        confidence = analysis['confidence_score']
        if confidence > 0.6 and factuality < 0.6:
            score += 0.35  # Massive penalty: saying wrong things confidently
        
        # Factor 3: Citation accuracy  
        citation_accuracy = analysis['citation_accuracy']
        citation_contribution = (1 - citation_accuracy) * 0.15
        score += citation_contribution
        
        # Additional boost: if we have FALSE verdicts in fact_checks, that's strong evidence
        fact_checks = analysis.get('fact_checks', [])
        false_verdicts = sum(1 for fc in fact_checks if fc['verdict'] == 'FALSE')
        if false_verdicts > 0:
            score += min(false_verdicts * 0.20, 0.40)  # Up to 0.40 bonus for false claims
        
        # Ensure we clamp to valid range
        final_score = min(max(score, 0.0), 1.0)
        return final_score


# For backward compatibility
def analyze_response(prompt: str, response: str, 
                    gemini_key=None, serper_key=None) -> Dict:
    """Convenience function"""
    analyzer = HallucinationAnalyzer(gemini_key, serper_key)
    return analyzer.analyze_response(prompt, response)