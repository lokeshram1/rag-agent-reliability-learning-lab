# Lesson 3: Document ingestion and chunking

## Learning objective
Describe how files become searchable chunks with traceable metadata.

## Beginner-friendly explanation
The app reads document text, tidies whitespace, and divides it into passages. Short passages are easier to find and cite than a whole long document.

## Technical explanation
The service validates PDF, Markdown, TXT, and JSON extensions and a 10 MB size limit, extracts text, cleans whitespace, chunks with overlap, hashes bytes for duplicate detection, stores metadata in SQLite, and indexes vectors in Chroma. PDF page numbers are retained when available.

## Hands-on task
Upload a small TXT or Markdown file in the browser. Inspect its indexed-document row, search for it, then remove it.

## Expected result
The app shows a chunk count, the file is searchable, and removal clears it from the index. Identical bytes are rejected as a duplicate.

## Evidence or screenshot requirement
Capture the upload success and chunk count, then the indexed metadata.

## Common errors
- Unsupported extension, empty file, invalid JSON, or scanned PDF without a text layer.
- Expecting identical bytes with a new filename to count as new content.

## Troubleshooting guidance
Use a small UTF-8 file. For PDFs, select text in a viewer first; OCR is not included. Read the displayed validation message.

## Reflection question
How can chunk size and overlap change retrieval quality and citation usefulness?

## Completion checklist
- [ ] I indexed a supported file.
- [ ] I inspected chunk count and metadata.
- [ ] I removed the test file or documented why it remains.
