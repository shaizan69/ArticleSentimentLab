#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import re
import sys
import logging
import argparse
import requests
import pandas as pd
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from bs4 import BeautifulSoup
from textblob import TextBlob
from nltk.corpus import stopwords

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('text_analysis.log')
    ]
)

# Download required NLTK resources
try:
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
except Exception as e:
    logging.error(f"Error downloading NLTK resources: {e}")
    # Continue anyway, as we'll handle missing resources in the code

def load_word_lists():
    """Load positive and negative word lists from MasterDictionary."""
    try:
        # Load positive words
        with open('MasterDictionary/MasterDictionary/positive-words.txt', 'r', encoding='utf-8', errors='ignore') as f:
            positive_words = set(line.strip() for line in f if line.strip() and not line.startswith(';'))
        
        # Load negative words
        with open('MasterDictionary/MasterDictionary/negative-words.txt', 'r', encoding='utf-8', errors='ignore') as f:
            negative_words = set(line.strip() for line in f if line.strip() and not line.startswith(';'))
        
        # Load stop words from all files
        stop_words_path = 'StopWords/StopWords'
        stop_words = set()
        for filename in os.listdir(stop_words_path):
            if filename.startswith('StopWords_') and filename.endswith('.txt'):
                file_path = os.path.join(stop_words_path, filename)
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    stop_words.update(line.strip().lower() for line in f if line.strip())
        
        # Add NLTK stopwords if available, otherwise continue without them
        try:
            stop_words.update(stopwords.words('english'))
        except Exception as e:
            logging.warning(f"NLTK stopwords not available: {e}")
        
        return positive_words, negative_words, stop_words
    
    except Exception as e:
        logging.error(f"Error loading word lists: {e}")
        sys.exit(1)

def fetch_article(url):
    """Fetch article content from the given URL."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return response.text
    except requests.RequestException as e:
        logging.error(f"Error fetching URL {url}: {e}")
        return None

def parse_article(html_content):
    """Extract article title and main content from HTML."""
    if not html_content:
        return None, None
    
    try:
        soup = BeautifulSoup(html_content, 'html.parser')
        
        # Extract title 
        title = soup.title.text.strip() if soup.title else ""
        
        # Remove script, style, header, footer, and nav elements
        for element in soup(['script', 'style', 'header', 'footer', 'nav', 'aside', 'iframe', 'form']):
            element.decompose()
        
        # Extract article content from main, article, or div with certain classes/IDs
        article_containers = soup.select('main, article, .article, .post, .content, #content, #main, [itemprop="articleBody"]')
        if article_containers:
            article_text = article_containers[0].get_text(separator=' ', strip=True)
        else:
            # Fallback to paragraphs in the body
            paragraphs = soup.find_all('p')
            article_text = ' '.join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 50)
        
        # Clean up the text
        article_text = re.sub(r'\s+', ' ', article_text)
        
        return title, article_text
    
    except Exception as e:
        logging.error(f"Error parsing HTML content: {e}")
        return None, None

def count_syllables(word):
    """Count syllables in a word using a basic approach."""
    word = word.lower()
    # Remove trailing e if not the only vowel
    if word.endswith('e') and len(word) > 2:
        word = word[:-1]
    
    # Count vowel groups
    vowels = "aeiouy"
    count = 0
    prev_char_is_vowel = False
    
    for char in word:
        is_vowel = char in vowels
        if is_vowel and not prev_char_is_vowel:
            count += 1
        prev_char_is_vowel = is_vowel
    
    # Ensure at least one syllable
    return max(1, count)

def is_complex_word(word, stop_words):
    """Determine if a word is complex (3+ syllables)."""
    # Skip stop words and words with less than 3 characters
    if word.lower() in stop_words or len(word) < 3:
        return False
    
    return count_syllables(word) >= 3

def count_personal_pronouns(text):
    """Count personal pronouns in the text."""
    # Regex pattern for personal pronouns, excluding the word 'US' (United States)
    pattern = r'\b(?:I|we|my|ours?|us|mine)\b'
    # Case insensitive match, excluding standalone 'US'
    matches = re.findall(pattern, text, re.IGNORECASE)
    # Filter out 'US' when it's likely referring to United States (uppercase)
    filtered_matches = [m for m in matches if not (m.lower() == 'us' and m == 'US')]
    return len(filtered_matches)

def analyze_text(text, positive_words, negative_words, stop_words):
    """Perform text analysis and return metrics."""
    if not text or text.isspace():
        logging.warning("Empty text provided for analysis")
        return {metric: 0 for metric in [
            "POSITIVE_SCORE", "NEGATIVE_SCORE", "POLARITY_SCORE", 
            "SUBJECTIVITY_SCORE", "AVG_SENTENCE_LENGTH", "PERCENTAGE_OF_COMPLEX_WORDS",
            "FOG_INDEX", "AVG_NUMBER_OF_WORDS_PER_SENTENCE", "COMPLEX_WORD_COUNT",
            "WORD_COUNT", "SYLLABLE_PER_WORD", "PERSONAL_PRONOUNS", "AVG_WORD_LENGTH"
        ]}
    
    try:
        # Tokenize text into sentences and words
        # Use a simple sentence tokenizer if NLTK's fails
        try:
            sentences = sent_tokenize(text)
        except Exception:
            # Fallback to simple splitting on common sentence endings
            text = re.sub(r'([.!?])\s*', r'\1\n', text)
            sentences = [s.strip() for s in text.split('\n') if s.strip()]
        
        # Process each sentence and compute word-level metrics
        word_count = 0
        complex_word_count = 0
        total_syllables = 0
        total_word_length = 0
        positive_count = 0
        negative_count = 0
        
        # Process each sentence
        for sentence in sentences:
            # Use a simple word tokenizer if NLTK's fails
            try:
                words = word_tokenize(sentence)
            except Exception:
                # Fallback to simple splitting on whitespace and removing punctuation
                words = re.findall(r'\b[a-zA-Z]+\b', sentence)
            
            # Filter out punctuation and convert to lowercase
            words = [word.lower() for word in words if word.isalpha()]
            
            word_count += len(words)
            
            for word in words:
                # Skip stop words for some metrics
                if word in stop_words:
                    continue
                
                # Count positive and negative words
                if word in positive_words:
                    positive_count += 1
                if word in negative_words:
                    negative_count += 1
                
                # Complex word check
                if is_complex_word(word, stop_words):
                    complex_word_count += 1
                
                # Syllables
                syllables = count_syllables(word)
                total_syllables += syllables
                
                # Word length
                total_word_length += len(word)
        
        # Compute metrics
        avg_sentence_length = word_count / max(1, len(sentences))
        avg_word_length = total_word_length / max(1, word_count)
        syllable_per_word = total_syllables / max(1, word_count)
        pct_complex_words = (complex_word_count / max(1, word_count)) * 100
        fog_index = 0.4 * (avg_sentence_length + pct_complex_words)
        
        # Use TextBlob for sentiment analysis
        blob = TextBlob(text)
        sentiment = blob.sentiment
        
        # Polarity score (normalized)
        polarity_score = (positive_count - negative_count) / ((positive_count + negative_count) + 0.000001)
        
        # Subjectivity score
        subjectivity_score = sentiment.subjectivity
        
        # Count personal pronouns
        personal_pronouns_count = count_personal_pronouns(text)
        
        return {
            "POSITIVE_SCORE": positive_count,
            "NEGATIVE_SCORE": negative_count,
            "POLARITY_SCORE": polarity_score,
            "SUBJECTIVITY_SCORE": subjectivity_score,
            "AVG_SENTENCE_LENGTH": avg_sentence_length,
            "PERCENTAGE_OF_COMPLEX_WORDS": pct_complex_words,
            "FOG_INDEX": fog_index,
            "AVG_NUMBER_OF_WORDS_PER_SENTENCE": avg_sentence_length,  # Same as AVG_SENTENCE_LENGTH
            "COMPLEX_WORD_COUNT": complex_word_count,
            "WORD_COUNT": word_count,
            "SYLLABLE_PER_WORD": syllable_per_word,
            "PERSONAL_PRONOUNS": personal_pronouns_count,
            "AVG_WORD_LENGTH": avg_word_length
        }
        
    except Exception as e:
        logging.error(f"Error analyzing text: {e}")
        return {metric: 0 for metric in [
            "POSITIVE_SCORE", "NEGATIVE_SCORE", "POLARITY_SCORE", 
            "SUBJECTIVITY_SCORE", "AVG_SENTENCE_LENGTH", "PERCENTAGE_OF_COMPLEX_WORDS",
            "FOG_INDEX", "AVG_NUMBER_OF_WORDS_PER_SENTENCE", "COMPLEX_WORD_COUNT",
            "WORD_COUNT", "SYLLABLE_PER_WORD", "PERSONAL_PRONOUNS", "AVG_WORD_LENGTH"
        ]}

def process_urls(input_file):
    """Process URLs from input file and analyze the articles."""
    # Load word lists
    positive_words, negative_words, stop_words = load_word_lists()
    
    # Create output directory if it doesn't exist
    os.makedirs('extracted_articles', exist_ok=True)
    
    try:
        # Read input Excel file
        input_df = pd.read_excel(input_file)
        
        # Check required columns
        if 'URL_ID' not in input_df.columns or 'URL' not in input_df.columns:
            logging.error("Input file must have 'URL_ID' and 'URL' columns")
            sys.exit(1)
        
        # Initialize result dataframe
        results = []
        
        # Process each URL
        total_urls = len(input_df)
        for idx, row in input_df.iterrows():
            url_id = row['URL_ID']
            url = row['URL']
            
            logging.info(f"Processing {idx+1}/{total_urls}: URL_ID={url_id}")
            
            if pd.isna(url) or not url:
                logging.warning(f"Skipping empty URL for URL_ID={url_id}")
                continue
            
            # Fetch and parse article
            html_content = fetch_article(url)
            title, article_text = parse_article(html_content)
            
            if not title or not article_text:
                logging.warning(f"Failed to extract content for URL_ID={url_id}")
                # Add empty row with just URL_ID and URL
                results.append({
                    'URL_ID': url_id,
                    'URL': url,
                    **{metric: 0 for metric in [
                        "POSITIVE_SCORE", "NEGATIVE_SCORE", "POLARITY_SCORE", 
                        "SUBJECTIVITY_SCORE", "AVG_SENTENCE_LENGTH", "PERCENTAGE_OF_COMPLEX_WORDS",
                        "FOG_INDEX", "AVG_NUMBER_OF_WORDS_PER_SENTENCE", "COMPLEX_WORD_COUNT",
                        "WORD_COUNT", "SYLLABLE_PER_WORD", "PERSONAL_PRONOUNS", "AVG_WORD_LENGTH"
                    ]}
                })
                continue
            
            # Save extracted text
            full_text = f"{title}\n\n{article_text}"
            output_path = os.path.join('extracted_articles', f"{url_id}.txt")
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(full_text)
            
            # Analyze text
            analysis_results = analyze_text(full_text, positive_words, negative_words, stop_words)
            
            # Add URL_ID and URL to results
            results.append({
                'URL_ID': url_id,
                'URL': url,
                **analysis_results
            })
        
        # Create output dataframe
        output_df = pd.DataFrame(results)
        
        # Ensure URL_ID is the first column
        column_order = ['URL_ID', 'URL'] + [col for col in output_df.columns if col not in ['URL_ID', 'URL']]
        output_df = output_df[column_order]
        
        # Save to Excel
        output_df.to_excel('output.xlsx', index=False)
        logging.info(f"Analysis complete. Results saved to output.xlsx")
        
    except Exception as e:
        logging.error(f"Error processing URLs: {e}")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description='Extract and analyze web articles')
    parser.add_argument('--input', type=str, default='Input.xlsx', help='Input Excel file path')
    args = parser.parse_args()
    
    process_urls(args.input)

if __name__ == "__main__":
    main() 