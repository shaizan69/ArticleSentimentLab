# Web Article Text Analysis

## Overview
This project automates the extraction and analysis of web articles from a list of URLs. It fetches each article, extracts the main content, and performs sentiment and readability analysis, outputting the results to an Excel file. The script is designed for batch processing and is useful for content analysis, sentiment research, and readability studies.

## Features
- **Batch Processing:** Analyze multiple articles from a list of URLs in an Excel file.
- **Web Scraping:** Extracts the main content and title from each article.
- **Text Analysis:**
  - Sentiment analysis (positive/negative word count, polarity, subjectivity)
  - Readability metrics (FOG index, average sentence length, complex word count, etc.)
  - Personal pronoun detection
- **Custom Dictionaries:** Uses custom positive/negative word lists and stopword lists.
- **Logging:** Progress and errors are logged to both the console and a log file.
- **Output:**
  - Extracted article text saved as individual `.txt` files
  - Analysis results saved in `output.xlsx`

## Folder Structure
```
.
├── main.py
├── Input.xlsx                # Input file with URL_ID and URL columns
├── output.xlsx               # Output file with analysis results (generated)
├── extracted_articles/       # Folder for extracted article text files (generated)
├── MasterDictionary/
│   └── MasterDictionary/
│       ├── positive-words.txt
│       └── negative-words.txt
├── StopWords/
│   └── StopWords/
│       ├── StopWords_Auditor.txt
│       ├── StopWords_Currencies.txt
│       ├── StopWords_DatesandNumbers.txt
│       ├── StopWords_Generic.txt
│       ├── StopWords_GenericLong.txt
│       ├── StopWords_Geographic.txt
│       └── StopWords_Names.txt
└── ...
```

## Requirements
- Python 3.7+
- pip (Python package manager)

### Python Packages
- pandas
- requests
- beautifulsoup4
- nltk
- textblob

You can install the required packages using:
```bash
pip install -r requirements.txt
```
Or manually:
```bash
pip install pandas requests beautifulsoup4 nltk textblob
```

## Setup
1. **Clone or download this repository.**
2. **Ensure the following folders and files exist:**
   - `MasterDictionary/MasterDictionary/positive-words.txt`
   - `MasterDictionary/MasterDictionary/negative-words.txt`
   - `StopWords/StopWords/StopWords_*.txt` (various stopword files)
3. **Prepare your input Excel file:**
   - Name: `Input.xlsx` (or specify a different file with `--input`)
   - Columns required: `URL_ID`, `URL`

## Usage
Run the script from the command line:
```bash
python main.py --input Input.xlsx
```
- The `--input` argument is optional (defaults to `Input.xlsx`).
- The script will process each URL, extract and analyze the article, and save results to `output.xlsx`.
- Extracted article text will be saved in the `extracted_articles/` folder.
- Logs are written to `text_analysis.log`.

## Output
- **output.xlsx:** Contains one row per URL with all analysis metrics.
- **extracted_articles/**: Contains `.txt` files for each article, named by `URL_ID`.
- **text_analysis.log:** Log file with progress and error messages.

## Troubleshooting
- **Missing Folders/Files:**
  - Ensure `MasterDictionary` and `StopWords` folders are present with the required files.
- **NLTK Errors:**
  - The script attempts to download required NLTK resources (`punkt`, `stopwords`) automatically. If you see errors, check your internet connection or install manually:
    ```python
    import nltk
    nltk.download('punkt')
    nltk.download('stopwords')
    ```
- **Excel File Issues:**
  - Input file must have `URL_ID` and `URL` columns.
- **Other Errors:**
  - Check `text_analysis.log` for details.

## Customization
- You can add or modify stopword files in `StopWords/StopWords/`.
- You can update positive/negative word lists in `MasterDictionary/MasterDictionary/`.

## License
This project is for educational and research purposes.